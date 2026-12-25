// The finishing touch over the whole mix, as a mastering engineer would add. `pF "finish"` on d1,
// from 0 (off) to 1. It stays as it was while d1 rests, so a quiet section doesn't jump.
{ |numChannels, bus|
	[
		// Sits on d1, and only passes the knob on.
		SynthDef("dirt_finish" ++ numChannels, { |dryBus, effectBus, gate = 1, finish = 0|
			DirtPause.ar(In.ar(dryBus, numChannels), graceTime: 4);
			Out.kr(bus, finish);
			EnvGen.kr(Env.asr, gate, doneAction: 2);
		}, [\ir, \ir]),

		// Comes after every channel.
		SynthDef(\finish, {
			var clean = In.ar(0, 2), amount = In.kr(bus).clip(0, 1).lag(0.05);
			var middle = clean.sum * 0.5, side = (clean[0] - clean[1]) * 0.5;
			var sound, squashed;
			// bass in the middle, and no rumble
			side = HPF.ar(HPF.ar(side, 120), 120);
			sound = HPF.ar(HPF.ar([middle + side, middle - side], 25), 25);
			// less mud, more air
			sound = BHiShelf.ar(BPeakEQ.ar(sound, 280, 1, -1.5 * amount), 9000, 1, 2.5 * amount);
			// a flattened copy underneath brings up everything between the hits
			squashed = Compander.ar(sound, HPF.ar(sound.sum * 0.5, 100), 0.03, 1, 0.3, 0.01, 0.15);
			sound = sound + (squashed * 1.8 * amount);
			// Turns the loudest moments down, looking ahead so it can do it smoothly. Any quicker
			// and it would follow each wave of the bass, which crackles.
			sound = Limiter.ar(sound * (1 + (0.5 * amount)), 0.9, 0.03);
			ReplaceOut.ar(0, XFade2.ar(clean, sound, (amount * 50).min(1) * 2 - 1));
		})
	]
}
