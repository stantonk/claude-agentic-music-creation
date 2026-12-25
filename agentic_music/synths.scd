// `trancesaw`: seven saw waves, tuned slightly apart like the Roland JP-8000's Super Saw. The tunings,
// levels and curve were measured in https://www.adamszabo.com/internet/adam_szabo_how_to_emulate_the_super_saw.pdf
// `spread`: how far apart they are tuned. It grows slowly, and is sour near 1.
// `sides`: how loud the six outer waves are. `width`: how far left and right they sit.
// `duck`: how far the sound dips on every beat, to make way for the kick.
{ |numChannels|
	var tunings = [-0.11002313, -0.06288439, -0.01952356, 0, 0.01991221, 0.06216538, 0.10745242];
	var places = [-0.9, 0.6, -0.3, 0, 0.3, -0.6, 0.9];
	var curve = [
		0.0030115596, 0.6717417634, -24.1878824391, 404.2703938388, -3425.0836591318, 17019.9518580080,
		-53046.9642751875, 106649.6679158292, -138150.6761080548, 111363.4808729368, -50818.8652045924,
		10028.7312891634
	];
	[
		SynthDef(\trancesaw, {
			|out, freq = 440, sustain = 1, pan = 0, speed = 1, accelerate = 0,
			spread = 0.4, sides = 0.7, width = 0.8, duck = 0, cycle = 0, cps = 0.5|
			var amount = curve.collect { |each, power| each * (spread ** power) }.sum;
			var pitch = freq * DirtFreqScale.kr(speed, accelerate, sustain);
			var middle = (-0.55366 * sides) + 0.99785;
			var outer = (-0.73764 * sides.squared) + (1.2841 * sides) + 0.044372;
			var waves = tunings.collect { |tuning, i|
				// A new starting point for each wave on every note keeps it alive.
				var wave = SawDPW.ar(pitch * (1 + (tuning * amount)), Rand(-1.0, 1.0));
				Pan2.ar(wave, places[i] * width, if(tuning == 0) { middle } { outer })
			};
			var sound = HPF.ar(waves.sum, pitch) * 1.5; // no mud below the note
			var beat = ((cycle * 4) + Sweep.ar(1, cps * 4)).wrap(0, 1);
			var room = 1 - (duck * (1 - (beat * 1.5)).max(0));
			// SuperDirt ends the note, and `fadeTime` lets it ring.
			var hold = EnvGen.ar(Env.linen(0.003, sustain + 5, 0.01), doneAction: 2);
			Out.ar(out, DirtPan.ar(sound, numChannels, pan, hold * Lag.ar(room, 0.002)));
		}),
		// `riser`: the rush of air before a drop. One long note is soft noise, different in each ear,
		// through a filter that opens from `risefrom` to `riseto` (in Hz) over the note. It comes out of nothing,
		// rushes in at the end and stops dead. `jet` is how much it rings like a plane going over (0 to 1).
		// `late` is how long it waits before rushing in: 5 is the last third of the note, and 2 is most of it.
// `clearlows` (in Hz) is how high its rumble is cut away by the very end, so the drop's bass lands in
// empty space. The rumble stays whole until the last eighth of the note. 40 leaves it alone.
		SynthDef(\riser, { |out, sustain = 1, pan = 0, risefrom = 300, riseto = 9000, jet = 0.5, late = 5, clearlows = 40|
			var cutoff = XLine.kr(risefrom, riseto, sustain);
			var noise = { PinkNoise.ar } ! 2;
			var floor = 40 * ((clearlows / 40) ** (Line.kr(0, 1, sustain) ** 8));
	var air = HPF.ar(RLPF.ar(noise, cutoff, 0.5), floor) * 3;
			var ring = CombL.ar(air, 0.05, 4 / cutoff, 54 / cutoff);
			var rush = EnvGen.ar(Env([0, 1, 0], [0.995, 0.005], [late, 0]), timeScale: sustain, doneAction: 2);
			Out.ar(out, DirtPan.ar(air + (jet * ring), numChannels, pan, rush));
		})
	]
}
