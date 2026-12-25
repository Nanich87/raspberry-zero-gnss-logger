#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ReachView code is placed under the GPL license.
# Written by Egor Fedorov (egor.fedorov@emlid.com)
# Copyright (c) 2015, Emlid Limited
# All rights reserved.

# If you are interested in using ReachView code as a part of a
# closed source project, please contact Emlid Limited (info@emlid.com).

# This file is part of ReachView.

# ReachView is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

# ReachView is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.

# You should have received a copy of the GNU General Public License
# along with ReachView.  If not, see <http://www.gnu.org/licenses/>.

import time
import signal
import pexpect
from threading import Semaphore, Thread

import satellites


# This module automates working with RTKRCV directly
# You can get sat levels, current status, start and restart the software

class RtkController:

	def __init__(self, rtklib_path):

		self.bin_path = rtklib_path + '/app/consapp/rtkrcv/gcc'
		self.config_path = rtklib_path + '/app/consapp/rtkrcv'

		self.child = 0

		self.mark = {}
		self.status = {}
		self.obs_rover = {}
		self.obs_base = {}
		self.info = {}
		self.semaphore = Semaphore()

		self.started = False
		self.launched = False
		self.current_config = ''

	def expectAnswer(self, last_command=''):
		a = self.child.expect(['rtkrcv>', pexpect.EOF, 'error'])

		if a == 1:
			print("got EOF while waiting for rtkrcv> . Shutting down")
			print("This means something went wrong and rtkrcv just stopped")
			print("output before exception: " + str(self.child))
			return -1

		if a == 2:
			print("Could not " + last_command + ". Please check path to binary or config name")
			print("You may also check serial port for availability")
			return -2

		return 1

	def launch(self, config_name=None):
		if config_name is None:
			config_name = 'rtkrcv.conf'

		if not self.launched:

			self.semaphore.acquire()

			if '/' in config_name:
				spawn_command = self.bin_path + '/rtkrcv -o ' \
					+ config_name
			else:
				spawn_command = self.bin_path + '/rtkrcv -o ' \
					+ self.config_path + '/' + config_name

			self.child = pexpect.spawn(spawn_command,
					cwd=self.bin_path, echo=False, encoding="utf-8", codec_errors="replace")

			print("Launching rtklib with: " + spawn_command)

			if self.expectAnswer('spawn') < 0:
				self.semaphore.release()
				return -1

			self.semaphore.release()
			self.launched = True
			self.current_config = config_name

			# launch success

			return 1

		# already launched

		return 2

	def shutdown(self):

		if self.launched:
			self.semaphore.acquire()

			# Ask rtkrcv to shut down through its console. Since RTKLIB 2.5
			# SIGUSR2 alone leaves the console thread waiting for input and
			# rtkrcv never exits, so the signal is only a fallback.
			try:
				if self.child.isalive():
					self.child.send('shutdown\r\n')
					self.child.expect(pexpect.EOF, timeout=10)
			except pexpect.TIMEOUT:
				print("rtkrcv did not exit after 'shutdown', sending SIGUSR2")
				self.child.kill(signal.SIGUSR2)
				try:
					self.child.expect(pexpect.EOF, timeout=5)
				except pexpect.TIMEOUT:
					print("rtkrcv still running, killing it")
					self.child.terminate(force=True)
			except pexpect.ExceptionPexpect:
				print("Already dead!")

			try:
				self.child.wait()
			except pexpect.ExceptionPexpect:
				pass

			if self.child.isalive():
				r = -1
			else:
				r = 1

			self.semaphore.release()
			self.launched = False

			return r

		# already shut down

		return 2

	def start(self):

		if not self.started:
			self.semaphore.acquire()

			self.child.send('start\r\n')

			if self.expectAnswer('start') < 0:
				self.semaphore.release()
				return -1

			self.semaphore.release()
			self.started = True

			return 1

		# already started

		return 2

	def stop(self):

		if self.started:
			self.semaphore.acquire()

			self.child.send('stop\r\n')

			if self.expectAnswer('stop') < 0:
				self.semaphore.release()
				return -1

			self.semaphore.release()

			self.started = False

			return 1

		# already stopped

		return 2

	def restart(self):

		if self.started:
			self.semaphore.acquire()

			self.child.send('restart\r\n')

			if self.expectAnswer('restart') < 0:
				self.semaphore.release()
				return -1

			self.semaphore.release()

			return 3
		else:
			return self.start()

	def loadConfig(self, config_name='rtkrcv.conf'):

		self.semaphore.acquire()

		if '/' not in config_name:
			self.child.send('load ' + '../' + config_name + '\r\n')
		else:
			self.child.send('load ' + config_name + '\r\n')

		if self.expectAnswer('load config') < 0:
			self.semaphore.release()
			return -1

		self.semaphore.release()

		self.current_config = config_name

		return 1

	def getStatus(self):

		self.semaphore.acquire()

		self.child.send('status\r\n')

		if self.expectAnswer('get status') < 0:
			self.semaphore.release()
			return -1

		status = self.child.before.split('\r\n')

		if status != {}:
			for line in status:
				spl = line.split(':', 1)

				if len(spl) > 1:

					param = spl[0].strip()
					value = spl[1].strip()

					self.status[param] = value

		self.semaphore.release()

		return 1

	def getMark(self):

		self.semaphore.acquire()

		self.child.send('mark\r\n')

		if self.expectAnswer('mark') < 0:
			self.semaphore.release()
			return -1

		mark = self.child.before.split('\r\n')

		if mark != {}:
			for line in mark:
				if '$MARK' in line:
					self.mark['mark'] = line

		self.semaphore.release()

		return 1

	def getObs(self):

		self.semaphore.acquire()

		self.obs_rover = {}
		self.obs_base = {}

		self.child.send('obs\r\n')

		if self.expectAnswer('get obs') < 0:
			self.semaphore.release()
			return -1

		obs = self.child.before.split('\r\n')
		obs = list(filter(None, obs))

		matching_strings = [s for s in obs if 'SAT' in s]

		if matching_strings != []:

			# find the header of the OBS table

			header_index = obs.index(matching_strings[0])

			# split the header string into columns

			header = obs[header_index].split()

			if 'S1' in header:

				# find the indexes of the needed columns

				sat_name_index = header.index('SAT')
				sat_level_index = header.index('S1')
				sat_input_source_index = header.index('R')

				if len(obs) > header_index + 1:

					# we have some info about the actual satellites:

					self.obs_rover = {}
					self.obs_base = {}

					for line in obs[header_index + 1:]:
						spl = line.split()

						if len(spl) > sat_level_index:
							name = spl[sat_name_index]
							level = spl[sat_level_index]

							# R parameter corresponds to the input source number

							if spl[sat_input_source_index] == '1':

								# we consider 1 to be rover,

								self.obs_rover[name] = level
							elif spl[sat_input_source_index] == '2':

								# 2 to be base

								self.obs_base[name] = level
				else:

					self.obs_base = {}
					self.obs_rover = {}

		self.semaphore.release()

		return 1

	def query(self, command, timeout=3):
		"""Output of a console command. Call it with the semaphore held."""

		# drop what is left of an earlier command that timed out, or its
		# prompt would be taken for the end of this one

		try:
			while True:
				self.child.read_nonblocking(4096, timeout=0)
		except pexpect.TIMEOUT:
			pass
		self.child.buffer = ''

		self.child.send(command + '\r\n')
		self.child.expect_exact('rtkrcv>', timeout=timeout)

		return self.child.before

	def setOption(self, name, value):
		"""Change an option of the loaded config; it applies at the next start."""

		with self.semaphore:
			try:
				return 'changed' in self.query('set ' + name + ' ' + value)
			except (pexpect.ExceptionPexpect, OSError):
				return False

	def getReception(self):
		"""What the rover receives, or None if rtkrcv is not running or does
		not answer (formats: see satellites.py):

		{"sats": [...], "base": {...} or None, "base_sats": number}"""

		with self.semaphore:
			if not (self.launched and self.started):
				return None

			try:
				positions = self.query('satellite -1')
				signals = self.query('observ -1')
				streams = self.query('stream')
			except (pexpect.ExceptionPexpect, OSError):
				return None

		return {
			"sats": satellites.merge(satellites.parse_satellite(positions),
				satellites.parse_observ(signals)),
			"base": satellites.parse_stream(streams),
			"base_sats": len(satellites.parse_observ(signals, "2")),
		}
