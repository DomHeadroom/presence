# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2014 Vincenzo Pirrone <pirrone.v@gmail.com>

import logging
import threading
import time

import serial
from django.conf import settings

logger = logging.getLogger(__name__)

# constants
MSG_OK = b"OK\r\n"
MSG_RING = b"\r\nRING\r\n"
MSG_BUSY = b"BUSY\r\n"
MSG_OPEN = b"atdt*\r"

INIT_COMMANDS = (b"at\r", b"atz\r", b"at*nc9\r", b"atx3\r", b"ats11=60\r", b"ats0=0\r")

ECHO_WAIT = 1
INIT_CMD_WAIT = 5


class Modem:
    def get_controller(self):
        pass


class ModemController:
    def setup(self, request):
        self.request = request


class DummyModem(Modem):
    def get_controller(self):
        return DummyController()


class DummyController(threading.Thread, ModemController):
    WAIT = 10

    def run(self):
        threading.Thread.run(self)
        time.sleep(DummyController.WAIT)
        self.request.done()


class AtlantisModem(Modem):
    PORT = "/dev/serial0"  # UART sui GPIO del Raspberry
    BAUDRATE = 115200

    @classmethod
    def _port(cls):
        return getattr(settings, "MODEM_PORT", cls.PORT)

    def _get_serial(self):
        return serial.Serial(self._port(), baudrate=self.BAUDRATE)

    @classmethod
    def is_available(cls):
        try:
            serial.Serial(cls._port(), baudrate=cls.BAUDRATE).close()
            return True
        except Exception as e:
            logger.warning(f"modem not available: {e}")
            return False

    def get_controller(self):
        logger.debug("opening serial port..")
        ser = self._get_serial()
        logger.debug("serial port opened")
        return AtlantisModemController(ser)


class AtlantisModemController(threading.Thread, ModemController):
    def __init__(self, serial):
        threading.Thread.__init__(self)
        self.serial = serial

    def setup(self, request, timeout=60):

        self.request = request

        try:
            self.serial.timeout = INIT_CMD_WAIT

            logger.debug("flushing buffers")
            self.serial.reset_input_buffer()
            self.serial.reset_output_buffer()

            logger.debug("sending init commands to modem..")
            for c in INIT_COMMANDS:
                logger.debug(f"sending {c}")
                self.serial.write(c)
                logger.debug("reading echo")
                echo = self.serial.readline()  # echo
                if len(echo) == 0:
                    raise IOError("no echo received")
                ok = self.serial.readline()
                if ok != MSG_OK:
                    raise IOError(f"error at comand: {c}")

            self.serial.timeout = timeout
            logger.debug("setup complete, controller in listen mode")

        except Exception as e:
            try:
                self.serial.close()
            except Exception:
                pass
            logger.exception(e)
            self.request.fail(str(e))

    def run(self):
        try:
            logger.debug("modem in listen mode")

            lineIn = self.serial.read(len(MSG_RING))
            if lineIn == MSG_RING:
                logger.debug("RING received")
                logger.debug("sending *")
                self.serial.write(MSG_OPEN)
                while lineIn != MSG_BUSY and len(lineIn) > 0:
                    lineIn = self.serial.readline()
                    logger.debug(f"modem: {lineIn.rstrip()}")
                if lineIn == MSG_BUSY:
                    logger.info("door opened")
                    self.request.done()
                else:
                    msg = f"invalid input: {lineIn.rstrip()}"
                    logger.error(msg)
                    self.request.info = msg
            else:
                msg = "no RING received"
                logger.debug(msg)
                self.request.fail(msg)

            logger.debug("closing serial port")
            self.serial.close()
        except Exception as e:
            logger.exception(e)
            self.request.fail(str(e))
