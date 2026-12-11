import re
import sys
import time
import threading
import queue
import faulthandler
import mimetypes
import subprocess
import urllib.request
from datetime import datetime
from pathlib import Path

import tkinter as tk
from PIL import Image, ImageTk

from gpiozero import LED, Button, DigitalOutputDevice
from picamera import PiCamera

import qrcode

# Photo strip layout, logo and bottom text live in strip.py
from strip import make_booth_image, printable_image

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

import logging
from logging.handlers import RotatingFileHandler

# Log to logs/photobooth.log. When it reaches 1 MB it's renamed
# photobooth.log.1 (and so on, keeping 5), so the logs never fill the card.
LOG_DIR = Path(__file__).resolve().parent / 'logs'
LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
  level=logging.INFO,
  format='%(asctime)s %(levelname)s: %(message)s',
  datefmt="%Y-%m-%d %H:%M:%S",
  handlers=[RotatingFileHandler(LOG_DIR / 'photobooth.log', maxBytes=1_000_000, backupCount=5)],
)

# Crash logging: any error nothing else catches, in the main program or in a
# background thread (the button's callbacks run in one), goes into the log as
# well as to the screen/terminal. faulthandler prints where the booth was if
# it crashes hard (e.g. Tk aborting); tools/launcher.sh saves that output in
# logs/booth-output.log.
faulthandler.enable()

def log_uncaught(exc_type, exc_value, exc_tb):
  logging.critical("Uncaught error", exc_info=(exc_type, exc_value, exc_tb))
  sys.__excepthook__(exc_type, exc_value, exc_tb)

def log_uncaught_in_thread(args):
  logging.critical("Uncaught error in thread %s", args.thread.name if args.thread else "?",
                   exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
  threading.__excepthook__(args)

sys.excepthook = log_uncaught
threading.excepthook = log_uncaught_in_thread


######################################################################
#
#     CONFIG SETTINGS
#     settings that users can change
#######################################################################
# path to the folder where the simplebooth script lives
SIMPLEPATH = Path('/home/pi/simplebooth')
# Store the files in the Pictures folder of the users' home directory
# Format: /home/<username>/Pictures/simplebooth_pictures/
BOOTH_IMAGE_PATH = Path(f'/home/pi/Pictures/simplebooth_pictures/')

# pinout https://pinout.xyz
# purple wire (switch) to physical/board pin 7
# black wire (both ground) to physical/board pin 9
# blue wire (led) to physical/board pin 11
BUTTON_PIN = 4
LED_PIN = 17
# The photo light's power button is "pressed" by an NPN transistor whose
# base is wired (through a 1k resistor) to this pin: physical pin 13, with
# ground on physical pin 14. Each tap toggles the light on or off, so the
# light must be OFF when the booth starts. See README for the wiring.
LIGHT_PIN = 27
LIGHT_TAP_SECONDS = 0.15

# Set the number of pictures to take
# currently, this program only prints one type of photo strip, three
# images stacked on top of each other. Things will break if you change
# this number to anything other than 3. Better functionality will come
# in the future...
NUM_PICS = 3

# The logo and text at the bottom of the photobooth strip are set in strip.py

PRINTER_NAME = "MITSUBISHI_CK60D70D707D"
# While a strip prints, "Please wait" stays on screen. The print job leaves
# the queue as soon as the printer has the data, about 10 seconds before the
# strip comes out, so the message stays up PRINT_FINISH_SECONDS longer than
# that. PRINT_WAIT_MAX is the longest it waits in all (so a jammed printer
# can't hold up the booth).
PRINT_FINISH_SECONDS = 15
PRINT_WAIT_MAX = 90

# Google Drive settings
# CRED_FILE is the service account key (keep very secret, no versioning;
# config/ is git-ignored).
# FOLDER_ID is the ID for the folder in the tinkertank.uva Google Drive where
# files are stored.
CRED_FILE = SIMPLEPATH / 'config' / 'service_account.json'

# simplebooth_photos
FOLDER_ID = '1FEH74jojf7WPOYk0ILqexKMs-ezGwGnE'

# LOTL2023
#FOLDER_ID = '1jAr4lmGHtwSUDuI6jT8k9XXIIYFnb1dw'
##################### END CONFIG SETTINGS ############################


######################################################################
#
#    GUI Settings
#
######################################################################
win = tk.Tk()
# Errors in screen callbacks are caught by Tk itself, so log those too
win.report_callback_exception = log_uncaught
win.attributes('-fullscreen', True)
screen_width = win.winfo_screenwidth()
win.grid_columnconfigure((0, 2), weight=1)
win.configure(bg="black")

# Create the instructions variable and label
instructions_text = tk.StringVar()
instructions_label = tk.Label(win, textvariable=instructions_text, font=("Arial", 85), wraplength=screen_width, bg="black", fg="white")
# Create the logo label
booth_icon = Image.open("simplebooth-icon.png")
pic = ImageTk.PhotoImage(booth_icon)
logo_label = tk.Label(win, image=pic, bg="black")
logo_label.image = pic
##################### END GUI SETTINGS ############################


######################################################################
#
#    HARDWARE SETUP
#
#######################################################################
# Button Settings
# set up button and LED objects
blue_button = Button(BUTTON_PIN)
blue_led = LED(LED_PIN)

# Photo light: "presses" the light's power button
light_button = DigitalOutputDevice(LIGHT_PIN)

# What the light should be, counting our own taps (it can't be read back).
# Assumes the light was off when the booth started.
light_is_on = False

def tap_light():
  """Simulate a short press of the light's power button (toggles it)."""
  global light_is_on
  light_button.on()
  time.sleep(LIGHT_TAP_SECONDS)
  light_button.off()
  light_is_on = not light_is_on

# Camera settings
# resolution based on the attached monitor
camera = PiCamera(resolution=(1920, 1080), framerate=15, sensor_mode=5)
# flip horizontally so it doesn't look backwards
camera.hflip = True
# flip camera vertically, upside down or right side up
# camera.rotation = 180
##################### END HARDWARE SETUP ############################


######################################################################
#
#    Functions
#
#######################################################################

# ---- Screen updates --------------------------------------------------
# Tk must only be used from the main thread. The photo session runs in a
# background thread, so it changes the screen through on_screen(), which
# hands the change to the main thread and waits until it's done.
screen_jobs = queue.Queue()


def on_screen(func, *args):
  """Run func(*args) on the main (Tk) thread and return its result.
  Safe to call from any thread."""
  if threading.current_thread() is threading.main_thread():
    return func(*args)
  done = threading.Event()
  result = {}
  def job():
    try:
      result['value'] = func(*args)
    except BaseException as error:
      result['error'] = error
    finally:
      done.set()
  screen_jobs.put(job)
  done.wait()
  if 'error' in result:
    raise result['error']
  return result.get('value')


def run_screen_jobs():
  """Main thread: carry out queued screen changes, then check again soon."""
  while True:
    try:
      job = screen_jobs.get_nowait()
    except queue.Empty:
      break
    job()
  win.after(20, run_screen_jobs)


def show_message(text, logo=True):
  """(Main thread) Show the logo, if wanted, above a line of text."""
  if logo:
    logo_label.grid(row=0, column=1, sticky="ew")
  else:
    logo_label.grid_remove()
  instructions_text.set(text)
  instructions_label.grid(row=1, column=1, sticky="ew")


def clear_screen(background="black"):
  """(Main thread) Hide the logo and text and set the background color."""
  logo_label.grid_remove()
  instructions_text.set("")
  instructions_label.grid_remove()
  win.configure(bg=background)


def show_qr(image_path, text):
  """(Main thread) Show the QR code image above the text. Returns its label."""
  show_message(text, logo=False)
  qr_image = tk.PhotoImage(file=image_path)
  qr_label = tk.Label(win, image=qr_image, bg="black")
  qr_label.image = qr_image       # keep a reference so Tk doesn't lose it
  qr_label.grid(row=0, column=1, sticky="ew")
  return qr_label


# ---- Booth -------------------------------------------------------------
session_running = threading.Lock()


def main_screen():
  """Show the main screen to get users to push the button."""
  logging.info('main_screen function begin')

  # Blink the button LED
  blue_led.blink()

  # Black background (in case a session stopped partway), logo and text
  on_screen(clear_screen, "black")
  on_screen(show_message, "Press the button to take pictures!")


def button_pressed():
  """The button was pressed: start a photo session in the background,
  unless one is already running."""
  if not session_running.acquire(blocking=False):
    logging.info("Button pressed during a session; ignored.")
    return
  threading.Thread(target=run_session, name="session", daemon=True).start()


def run_session():
  """(Background thread) Take the pictures, print them, and if
  available, upload them to Google Drive and show a QR code. Then
  show the main screen."""
  try:
    photo_session()
  finally:
    main_screen()
    session_running.release()


def photo_session():
  logging.info("button_pressed function begin")

  # Turn off the blinking
  blue_led.off()

  # Tell people to get ready, and give them 3 seconds
  on_screen(show_message, f"Get ready to take {NUM_PICS} pictures!")
  time.sleep(3)

  # Remove the logo and the instructions_text
  on_screen(clear_screen)

  # Start the camera, call the function to take pictures, and store
  # the paths to the pictures in the list
  logging.info("Starting picture taking process")
  camera.start_preview()
  tap_light()                 # light on
  try:
    images = take_pics(NUM_PICS)
  finally:
    tap_light()               # light off, even if taking pictures failed
  camera.stop_preview()
  logging.info("Ending picture taking process")

  # Make the photobooth image, and the doubled image for printing
  booth_image = make_booth_image(images)
  final_image = printable_image(booth_image)

  print_job = None
  if printer_check(PRINTER_NAME):
    logging.info("Printer check returned true. Print the images.")
    print_job = print_booth_image(final_image)


  # If connected to internet, upload image to Google Drive and create QR code.
  # Checked for every session, so a network that drops or comes back during
  # an event is noticed. If there's no network or the upload fails, the booth
  # carries on: the strip still prints and is kept on the Pi.
  fileUrl = None
  if has_internet():
    logging.info("Connected to Internet, send file to GDrive")
    fileUrl = upload_to_gdrive(booth_image)
  else:
    logging.info("No network connection, so skip the upload.")

  if fileUrl:
    logging.info("File uploaded to GDrive, so here's the QR code.")
    make_qr(fileUrl)
  else:
    logging.info("No QR code (offline or upload failed).")

  # Keep "Please wait" up until the strip has printed (if it's still printing
  # after the QR code). run_session() then goes back to the main screen.
  wait_for_print(print_job)


def take_pics(num_pics):
  """Take the pictures and return the path to the directory where the
  photos are stored."""
  logging.info("take_pics function begin.")

  # remove logo and instructions, and set the background to be white
  on_screen(clear_screen, "white")

  # Make a folder to store the photos of this session
  # Format the folder name as "YYYY-MM-DD-HH-MM-SS"
  timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
  Path(f'{str(BOOTH_IMAGE_PATH)}/{timestamp}').mkdir()
  folder_path = Path(f'{str(BOOTH_IMAGE_PATH)}/{str(timestamp)}')

  image_list = []

  # Loop to take num_pics number of pictures
  for i in range(1, num_pics+1):
    # Loop to show the countdown numbers
    for n in range(3, 0, -1):
      img = Image.open(f'{SIMPLEPATH}/count_down/{n}.png')
      pad = Image.new('RGBA', (
        ((img.size[0] + 31) // 32) * 32,
        ((img.size[1] + 15) // 16) * 16,
      ))
      pad.paste(img, (0, 0))
      # add the number as an overlay
      o = camera.add_overlay(pad.tobytes(), size=img.size)
      o.alpha = 32
      o.layer = 3
      time.sleep(1)
      camera.remove_overlay(o)
    # stop camera preview to show white screen for a split second
    camera.stop_preview()
    camera.start_preview()
    # image size based on three images for a classic photostrip
    # camera.capture(f'{folder_path}/{timestamp}_{i}.jpg', resize=(1080, 840))
    camera.capture(f'{folder_path}/{timestamp}_{i}.jpg', resize=(1100, 640))
    image_list.append(f'{folder_path}/{timestamp}_{i}.jpg')

  # return the background to black
  on_screen(clear_screen, "black")
  return image_list


def check_image_folder():
  """Check for base image folder. Create if it doesn't exist."""
  logging.info("check_image_folder function begin")

  if Path(BOOTH_IMAGE_PATH).exists():
    logging.info("Folder path exists: %s", BOOTH_IMAGE_PATH)
    return True
  else:
    Path(f'{str(BOOTH_IMAGE_PATH)}').mkdir()
    logging.warning("Folder path did not exist so it was created: %s", BOOTH_IMAGE_PATH)
    return True


def has_internet(host='https://google.com', timeout=5):
  """ Check if the Pi has connection to the internet """
  logging.info("has_internet function begin")

  try:
    urllib.request.urlopen(host, timeout=timeout)
    logging.info("Internet connection established.")
    return True
  except Exception as error:
    logging.warning("No internet connection: %s", error)
    return False


def upload_to_gdrive(file_path):
  """ Upload the photobooth image to the Google Drive folder and return the URL
  to dowload the image. """
  logging.info("upload_to_gdrive function begin")

  global CRED_FILE
  global FOLDER_ID

  SCOPES = ['https://www.googleapis.com/auth/drive.file']
  # Any failure (no key file, network drop, timeout, Drive error) is logged
  # and returns None so the booth keeps running.
  try:
    creds = service_account.Credentials.from_service_account_file(str(CRED_FILE))
    scoped = creds.with_scopes(SCOPES)

    file_name = Path(file_path).parts[5] + "-" + Path(file_path).name
    mime_type = mimetypes.guess_type(file_path)

    logging.info("Uploading file %s to GDrive.", file_name)
    service = build("drive", "v3", credentials=scoped)

    file_metadata = {'name': file_name, 'parents': [FOLDER_ID]}
    image_file = MediaFileUpload(file_path, mimetype=mime_type[0], resumable=True)
    file = service.files().create(body=file_metadata, media_body=image_file, fields='webViewLink').execute()
    return file.get('webViewLink')

  except HttpError as error:
    logging.warning("Drive refused the upload. Check that the service account "
                    "can write to folder %s. Error: %s", FOLDER_ID, error)
    return None
  except Exception:
    logging.exception("Can't upload to GDrive (network down, or is %s missing?)", CRED_FILE)
    return None


def make_qr(fileUrl):
  """ Create a QR code of the URL to download the image """
  logging.info("make_qr function begin")

  camera.stop_preview()
  qr = qrcode.make(fileUrl)
  qr.save(f'{SIMPLEPATH}/qrimage.png')
  qr_label = on_screen(show_qr, f'{SIMPLEPATH}/qrimage.png',
                       "While your photo is printing, scan this code to download your image!")
  time.sleep(20)
  on_screen(qr_label.destroy)


# - TODO: look into using pycups library
def print_booth_image(printable_image):
  """ Send the booth image to the printer. Return the print job's ID
  (e.g. 'MITSUBISHI_CK60D70D707D-5495'), or None if it couldn't be sent. """
  logging.info("print_booth_image function begin")
  try:
    logging.info("Printing image file.")
    output = subprocess.run(["lp", "-d", PRINTER_NAME, printable_image],
                            capture_output=True, text=True)
  except Exception:
    logging.exception("Image failed to print.")
    return None
  if output.returncode != 0:
    logging.warning("Image failed to print: %s", output.stderr.strip())
    return None
  # lp prints "request id is <job id> (1 file(s))"
  match = re.search(r"request id is (\S+)", output.stdout)
  job_id = match.group(1) if match else None
  logging.info("Print job: %s", job_id)
  return job_id


def print_job_active(job_id):
  """ True while the print job is still queued or printing. """
  try:
    output = subprocess.run(["lpstat", "-W", "not-completed", "-o", PRINTER_NAME],
                            capture_output=True, text=True, timeout=10)
  except Exception:
    logging.exception("Couldn't check the print queue.")
    return False
  return any(line.split()[:1] == [job_id] for line in output.stdout.splitlines())


def wait_for_print(job_id):
  """ Show "Please wait" while the strip prints, then return. Does nothing
  if there's no print job or it has already finished. """
  logging.info("wait_for_print function begin. job = %s", job_id)

  if not job_id or not print_job_active(job_id):
    return

  on_screen(show_message, "Please wait while the picture is printing.")

  start = time.time()
  while print_job_active(job_id):
    if time.time() - start >= PRINT_WAIT_MAX:
      logging.warning("Print job %s still not done after %d s; going back to the main screen.", job_id, PRINT_WAIT_MAX)
      return
    time.sleep(1)
  logging.info("Print job %s sent to the printer after %d s; waiting %d s for the strip.",
               job_id, time.time() - start, PRINT_FINISH_SECONDS)
  time.sleep(PRINT_FINISH_SECONDS)


def printer_check(printer_name):
  """ Check if the printer is connected """
  logging.info("printer_check function begin. printer_name = %s", printer_name)

  attached_printers = subprocess.run(['lpstat', '-p'], capture_output=True)
  if printer_name in attached_printers.stdout.decode('utf-8'):
    logging.info("Connected to %s", printer_name)
    return True
  else:
    logging.warning("Could not connect to printer: %s", printer_name)
    return False


######################################################################
#
#    Main Script Functionality
#
#######################################################################
# Check for the folder to store images.
check_image_folder()

# Call the main screen function to get things going, and listen for the
# button. The main thread runs Tk and carries out the session's screen changes.
main_screen()
blue_button.when_pressed = button_pressed
run_screen_jobs()


# Escape key closes app
def close_window(e):
  # Closed in the middle of the photos: turn the light back off, so it isn't
  # left on (which would make the next run's taps backwards)
  if light_is_on:
    logging.info("Closing during a session; turning the light off.")
    tap_light()
  win.destroy()
  exit()
win.bind('<Escape>', lambda e: close_window(e))

win.mainloop()
