// Effects that treat everything on a channel together, as a mixing desk would. All are off at 0.
{ |numChannels|
	// An overdriven valve. Plain tanh adds harsh false notes at this much distortion, so this
	// averages the curve between one sample and the next.
	var area = { |x| x.abs + (1 + (-2 * x.abs).exp).log };
	var valve = { |in, lean|
		var now = in + lean, before = Delay1.ar(now), step = now - before;
		var still = step.abs < 0.01;
		LeakDC.ar(Select.ar(still, [
			(area.(now) - area.(before)) / (step + still),
			((now + before) * 0.5).tanh
		]))
	};
	// Two diodes facing opposite ways, as in both pedals. They squash a sound, but it still gets
	// a little louder the harder it is pushed. Finds v in `v + (leak * sinh(v)) = in` with
	// Newton's method, and averages from one sample to the next as the valve does.
	var diodes = { |in, leak|
		var size = in.abs, guess = size / leak, v = size.min((guess + (guess.squared + 1).sqrt).log);
		var area, before, areaBefore, step, still;
		3.do { v = v - ((v + (leak * v.sinh) - size) / (1 + (leak * v.cosh))) };
		area = (size * v) - (v.squared * 0.5) - (leak * (v.cosh - 1));
		v = v * in.sign;
		before = Delay1.ar(in);
		areaBefore = Delay1.ar(area);
		step = in - before;
		still = step.abs < 0.01;
		Select.ar(still, [(area - areaBefore) / (step + still), (v + Delay1.ar(v)) * 0.5])
	};
	// A filter worked out from the parts of a circuit: `top` over `bottom` in powers of s,
	// highest first.
	var filter = { |in, top, bottom|
		var k = 2 * SampleRate.ir;
		var digital = { |c|
			var a = c[0] * k * k, b = c[1] * k;
			[a + b + c[2], 2 * (c[2] - a), a - b + c[2]]
		};
		var above = digital.(top), below = digital.(bottom);
		above = above / below[0];
		SOS.ar(in, above[0], above[1], above[2], (below[1] / below[0]).neg, (below[2] / below[0]).neg)
	};
	// How many volts a full-scale sound is when it reaches a pedal, to match a guitar's output.
	var volts = 4;
	// A pedal or an amp, with one knob from 0 to 1. At 0 it is out of the way.
	var box = { |name, circuit|
		SynthDef("dirt_" ++ name ++ numChannels, { |dryBus, effectBus, gate = 1|
			var clean = In.ar(dryBus, numChannels);
			var knob = NamedControl.kr(name.asSymbol, 0);
			var sound = circuit.(clean, knob);
			DirtPause.ar(clean, graceTime: 4);
			ReplaceOut.ar(dryBus, XFade2.ar(clean, sound, (knob.abs > 0).lag(0.02) * 2 - 1));
			EnvGen.kr(Env.asr, gate, doneAction: 2);
		}, [\ir, \ir])
	};
	[
		// Makes the guitars we have sound like the neck pickup of a Stratocaster: more of the
		// note itself, and less bite. It goes first, as the guitar comes before the pedals.
		box.("neckpickup", { |sound, neckpickup|
			sound = BLowShelf.ar(sound, 260, 1, 9 * neckpickup);
			BPeakEQ.ar(BPeakEQ.ar(sound, 330, 1.4, 5 * neckpickup), 1200, 1.2, -6 * neckpickup)
		}),

		// Ibanez Tube Screamer TS808, from its part values, with the tone knob halfway. What is
		// above 720 Hz is boosted until two silicon diodes squash it, on top of the clean guitar.
		// Values: https://www.electrosmash.com/posts/tube-screamer-analysis/
		box.("screamer", { |sound, screamer|
			var vt = 1.752 * 0.02585, is = 2.52e-9; // 1N4148 diodes
			var feedback = 51e3 + (500e3 * screamer.squared);
			var c = 0.22e-6, lean = 2e-4 * 220 * c + c; // the tone knob: 220 ohms, 0.22 uF, 20k pot
			var driven;
			sound = sound * volts;
			driven = filter.(sound, [0, 4700 * 0.047e-6, 0], [0, 4700 * 0.047e-6, 1]);
			sound = sound + (diodes.(driven * feedback / 4700 / vt, 2 * is * feedback / vt) * vt);
			sound = filter.(sound,
				[0, (lean + (c * 0.1)) * 1e-3, 2e-7],
				[c * lean, (1.1e-3 * lean) + (c * 2e-4) + (c * 1e-4), 1.1e-3 * 2e-4]
			);
			sound * 0.5 / volts
		}),

		// Klon Centaur, from its part values, with the treble knob halfway. The lows and low mids
		// stay clean, and everything above them goes through two germanium diodes.
		// Values: https://github.com/jatinchowdhury18/KlonCentaur
		box.("klon", { |sound, klon|
			var vt = 0.02585, is = 15e-6; // 1N34A diodes
			var pot = 102e3 - (100e3 * klon), treble = 3.9e-9;
			var top = [82e-9 * 390e-12 * pot * 15e3 * 422e3, (82e-9 * pot * 15e3) + (390e-12 * 422e3 * (pot + 15e3)), pot + 15e3];
			var clean, bright, driven;
			sound = sound * volts;
			// currents into the last op-amp: the clean lows, a little clean treble that fades as
			// the gain goes up, and the diodes
			clean = filter.(sound, [0, 0.1e-6, 0], [2.25e-6, 0.01665, 1]);
			bright = HPF.ar(sound, 300) * 1.2e-6 * (1 - klon) / (1 + (13 * klon));
			driven = filter.(sound, [2.25e-6, 1.65e-3, 0], [2.25e-6, 0.01665, 1]);
			driven = filter.(driven, top + [0, 82e-9 * 15e3 * 422e3, 422e3], top).clip2(4.5);
			driven = diodes.(driven / vt, 2 * is * 1000 / vt) * vt / 47e3;
			sound = filter.(clean + bright + driven, [0, 0, 392e3], [0, 820e-12 * 392e3, 1]);
			sound = filter.(sound,
				[0, treble * (1e-5 + (1 / 6800)), 1e-5 * ((1 / 6800) + (1 / 9700))],
				[0, treble * (1e-5 + (1 / 9700)), 1e-5 * ((1 / 6800) + (1 / 9700))]
			);
			sound * 0.5 / volts
		}),

		// A cranked Marshall into a cabinet of four 12-inch speakers. The strings of a chord
		// distort each other here, which is what makes a power chord growl. Choke the strings
		// before the amp (`# lpf 700 # hold 0.06 # release 0.09`) and it answers with a chunk.
		box.("guitaramp", { |sound, guitaramp|
			// two preamp valves, each leaning a different way. Cutting lows between them keeps
			// fast playing tight
			sound = HPF.ar(sound, 50);
			sound = sound + (HPF.ar(sound, 700) * 0.6);
			sound = valve.(sound * guitaramp.linexp(0, 1, 4, 80), 0.2);
			sound = HPF.ar(LPF.ar(sound, 7000), 60);
			sound = valve.(sound * 5, -0.3);
			// the tone knobs, then the power valves, pushed hardest where the speaker resonates
			sound = BPeakEQ.ar(LPF.ar(sound, 7000), 500, 0.8, -3);
			sound = BPeakEQ.ar(sound, 115, 1, 9);
			sound = valve.(sound * 1.6, 0);
			// the cabinet: a thump at the bottom, a bark at the top, and nothing above
			sound = BPeakEQ.ar(HPF.ar(sound, 75), 120, 0.9, 7);
			sound = BPeakEQ.ar(BPeakEQ.ar(sound, 420, 1, -4), 2600, 0.9, 4);
			LPF.ar(LPF.ar(sound, 4200), 4500) * 0.25 * \ampvolume.kr(0.5)
		}),

		// A Tone King Imperial: a warm American amp that only just breaks up, so it follows how
		// hard you play. Matched to a recording of a real one.
		box.("imperial", { |sound, imperial|
			sound = LPF.ar(HPF.ar(sound, 60), 8000);
			sound = valve.(sound * imperial.linexp(0, 1, 1.5, 24), 0.25);
			sound = valve.(BPeakEQ.ar(sound, 110, 1, 3) * 1.2, 0);
			sound = BPeakEQ.ar(HPF.ar(sound, 75), 800, 1, 3);
			sound = BLowShelf.ar(BHiShelf.ar(sound, 2000, 1, 12), 190, 1, 8);
			LPF.ar(LPF.ar(sound, 5500), 7500) * 0.35 * \ampvolume.kr(0.5)
		}),

		// The mixing desk, after the amp. `lowcut` is in Hz, and leaves room for the bass.
		box.("lowcut", { |sound, lowcut|
			var cutoff = lowcut.max(20);
			HPF.ar(HPF.ar(sound, cutoff), cutoff)
		}),

		// From -1 (left) to 1 (right). `pan` comes before the amp, which evens the sides out.
		box.("place", { |sound, place|
			Balance2.ar(sound[0], sound[1], place, 2.sqrt)
		}),

		// Squashes a drum kit: the hits get punchier and the room gets louder. `pF "squash"`, to 1.
		SynthDef("dirt_squash" ++ numChannels, { |dryBus, effectBus, gate = 1, squash = 0|
			var clean = In.ar(dryBus, numChannels);
			var sound = clean;
			var level = Amplitude.kr(sound.sum, 0.004, 0.09).max(0.001);
			var turnDown = (level / 0.05).max(1).pow(-0.7).lag(0.002);
			DirtPause.ar(clean, graceTime: 4);
			sound = sound * turnDown * 2.5;
			sound = BPeakEQ.ar(BPeakEQ.ar(sound, 380, 1, -5), 4200, 1, 5); // less box, more stick
			sound = (sound * 2).tanh * 0.5;
			ReplaceOut.ar(dryBus, (clean * (1 - (squash * 0.5))) + (sound * squash));
			EnvGen.kr(Env.asr, gate, doneAction: 2);
		}, [\ir, \ir])
	]
}
