# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2014 Vincenzo Pirrone <pirrone.v@gmail.com>

import logging
from time import sleep

import RPi.GPIO as GPIO
from django.conf import settings

logger = logging.getLogger(__name__)

GPIO.setmode(GPIO.BCM)

LOCK_PIN = getattr(settings, "LOCK_PIN", 4)
MAGNET_PIN = getattr(settings, "MAGNET_PIN", 17)

PULSE_SLEEP = getattr(settings, "PULSE_SLEEP", 1)
PULSE_ON = getattr(settings, "PULSE_ON", 0)
PULSE_OFF = getattr(settings, "PULSE_OFF", 1)

GPIO.setwarnings(False)

GPIO.setup(MAGNET_PIN, GPIO.IN)


def magnet_input():
    try:
        return GPIO.input(MAGNET_PIN)
    except Exception as e:
        logger.exception(e)
        return False


def send_open_pulse():
    try:
        GPIO.cleanup(LOCK_PIN)
        GPIO.setup(LOCK_PIN, GPIO.OUT, initial=PULSE_OFF)

        GPIO.output(LOCK_PIN, PULSE_ON)
        sleep(PULSE_SLEEP)
        GPIO.output(LOCK_PIN, PULSE_OFF)
        GPIO.cleanup(LOCK_PIN)

    except Exception as e:
        logger.exception(e)
