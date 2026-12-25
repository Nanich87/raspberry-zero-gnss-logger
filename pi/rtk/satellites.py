"""Parse the satellite and stream tables of rtkrcv's console.

"satellite" has the azimuth, elevation and used flag of each satellite,
"observ" the signal strength (C/N0) of each satellite being tracked.
merge() joins the two into a list of dicts:

	{"id", "sys", "az", "el", "snr", "used"}

az and el are None until rtkrcv has the satellite's ephemeris and a position;
snr is None if the receiver reports none on L1.

"stream" tells how much correction data has arrived, see parse_stream().
"""

SYSTEMS = {"G": "GPS", "R": "GLONASS", "E": "Galileo", "C": "BeiDou",
	"J": "QZSS", "I": "NavIC", "S": "SBAS"}


def system(sat):
	# RTKLIB writes SBAS satellites as a bare PRN, e.g. "123"
	return "SBAS" if sat[:1].isdigit() else SYSTEMS.get(sat[:1], "Other")


def parse_satellite(text):
	"""Output of "satellite -1": {id: (az, el, used)}.

	SAT  V    Az   El  L1  Fix1 ..."""
	sats = {}
	for line in text.splitlines():
		t = line.split()
		if len(t) < 4 or t[1] not in ("OK", "-"):
			continue   # header, command echo
		try:
			sats[t[0]] = (float(t[2]), float(t[3]), t[1] == "OK")
		except ValueError:
			continue
	return sats


def parse_observ(text, receiver="1"):
	"""Output of "observ -1" for one receiver, "1" rover or "2" base: {id: snr}.

	date time SAT R P1(m) L1(cyc) D1(Hz) S1 LLI

	S1 is taken from the end of the line, because the wide columns before it
	can run together."""
	sats = {}
	for line in text.splitlines():
		t = line.split()
		if len(t) < 6 or t[0].count("/") != 2 or t[3] != receiver:
			continue   # header, command echo, the other receiver
		try:
			snr = float(t[-2])
		except ValueError:
			continue
		sats[t[2]] = snr if snr > 0 else None
	return sats


def merge(positions, signals):
	"""Every satellite the rover tracks now, sorted by system, then number."""
	order = list(SYSTEMS.values())
	result = []
	for sat, snr in signals.items():
		az, el, used = positions.get(sat, (None, None, False))
		result.append({"id": sat, "sys": system(sat), "az": az, "el": el,
			"snr": snr, "used": used})
	result.sort(key=lambda s: (order.index(s["sys"]) if s["sys"] in order else len(order), s["id"]))
	return result


# "stream" prints fixed-width columns: the path takes 24 characters after these
_STREAM_PATH = 68
_STREAM_MESSAGE = _STREAM_PATH + 24 + 1


def parse_stream(text, name="input base"):
	"""One row of "stream": {"type", "bytes", "bps", "message"}, or None.

	Stream  Type  Fmt  S  In-byte  In-bps  Out-byte  Out-bps  Path  Message

	The path is left out on purpose: for NTRIP it starts with the caster's
	user name and password."""
	for line in text.splitlines():
		if not line.startswith(name + " "):
			continue
		t = line[len(name):_STREAM_PATH].split()
		try:
			# the format may be blank, so count from the end
			return {"type": t[0], "bytes": int(t[-4]), "bps": int(t[-3]),
				"message": line[_STREAM_MESSAGE:].strip()}
		except (IndexError, ValueError):
			return None
	return None
