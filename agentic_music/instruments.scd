// Loads the real instruments that scripts/install.sh downloads.
// Each name holds many recordings, with several takes of each.
// Drums: `n` picks how hard the hit is. 0 is the hardest, and higher is softer.
// `deadstrings`: a strum with the strings muted, all knock and no note. `n` 0 and 1 are two strums.
// Guitars, bass and piano: `note` picks the recording nearest that note. One pluck can bend and slide:
// `# pS "bend" (pure "0 0 0.5 0 0.6 2")` lists times in seconds and how many half steps away to be.
// `# pF "vibrato" 0.5` pushes the string up to that many half steps sharp and lets it back,
// over and over, once the note has settled.
{ |library, folder|
	var takes = IdentityDictionary.new; // name -> [[hardness or note, numbers of its recordings], ...]
	var gains = IdentityDictionary.new; // name -> what to multiply each recording's gain by
	var hardness = { |file| file.basename.findRegexp("_vl([0-9]+)")[1][1].asInteger };
	// These name their notes an octave high: a guitar's e3 is its low E string, MIDI note 40.
	var guitarNote = { |file|
		var name = file.basename.findRegexp("(?:^|_)([a-g])(b?)([0-9])_").flop[1];
		"c d ef g a b".find(name[1]) - name[2].size + (name[3].asInteger * 12)
	};
	// How many cents sharp the ringing guitars are, from low E (MIDI note 40) up, measured
	// 0.1 to 0.25 seconds into each note. Uncorrected, octaves come out audibly narrow.
	var sharp = (
		greenguitar: [
			10, 15, 24, 14, 14, 5, 15, 11, 9, 7, 5, 9,
			11, 6, 7, 13, 17, 13, 13, 5, 10, 8, 8, 8,
			5, 8, 5, 6, 4, 1, 3, -2, -4, -4, -3, -5,
			-7, -6, -11, -9, -10, -6, -10, -15, -11, -8, -13
		],
		blackguitar: [
			9, 10, 12, 10, -1, -3, 13, 6, 3, -3, 8, 13,
			14, 7, 6, 13, 20, 16, 10, 6, 9, 7, 4, 5,
			3, 5, 2, 2, 3, 3, 0, -1, -1, -1, -2, -3,
			-3, -5, -6, -5, -11, -7, -9, -6, -4, -8, -5
		]
	);
	var tuned = { |name|
		{ |file| var note = guitarNote.(file); note + ((sharp[name] ? []).at(note - 40) ? 0 / 100) }
	};
	// Plucked harder than this, the bass jumps sharp and sags like a rubber band. Its low E
	// is still 0.3 sharp, measured on all four takes.
	var bassNote = { |file| var note = guitarNote.(file); if(note == 28) { 28.3 } { note } };
	var rusty = "karoryfer.big-rusty-drums/Samples/";
	// The names ending in "room" are the same hits, heard by the microphones above the kit.
	var drums = [
		\rustykick, "kick_24/kick/kick",
		\rustykickroom, "kick_24/kick/oh",
		\rustysnare, "snare_14/center/top",
		\rustysnareroom, "snare_14/center/oh",
		\rustyrimshot, "snare_14/rimshot/top",
		\rustyrimshotroom, "snare_14/rimshot/oh",
		\rustysidestick, "snare_14/sidestick/top",
		\rustysidestickroom, "snare_14/sidestick/oh",
		\rustyhightom, "tom_14/center/cl",
		\rustyhightomroom, "tom_14/center/oh",
		\rustymidtom, "tom_15/center/cl",
		\rustymidtomroom, "tom_15/center/oh",
		\rustylowtom, "tom_18/center/cl",
		\rustylowtomroom, "tom_18/center/oh",
		\rustyhat, "hihat_14/cl/cl",
		\rustyhatroom, "hihat_14/cl/oh",
		\rustyloosehat, "hihat_14/qo/cl",
		\rustyloosehatroom, "hihat_14/qo/oh",
		\rustyopenhat, "hihat_14/open/cl",
		\rustyopenhatroom, "hihat_14/open/oh",
		\rustycrash, "crash_17/cr/cl",
		\rustycrashroom, "crash_17/cr/oh",
		\rustyride, "ride_22/rd/cl",
		\rustyrideroom, "ride_22/rd/oh",
		\rustybell, "ride_22/bl/cl",
		\rustybellroom, "ride_22/bl/oh"
	];

	var guitars = [
		\greenguitar, "karoryfer.black-and-green-guitars/Samples/green/ord/*",
		\greenguitarmute, "karoryfer.black-and-green-guitars/Samples/green/stac/*",
		\blackguitar, "karoryfer.black-and-green-guitars/Samples/black/ord/*",
		\blackguitarmute, "karoryfer.black-and-green-guitars/Samples/black/stac/*"
	];
	var load = { |name, path, sorting|
		var files = (folder +/+ path).pathMatch.sort { |a, b| sorting.(a) < sorting.(b) };
		if(files.notEmpty) {
			library.loadSoundFilePaths(files, name);
			takes[name] = files.collect(sorting).separate { |a, b| a != b };
			takes[name] = takes[name].collect { |group, i|
				[group[0], (0 .. group.size - 1) + takes[name].keep(i).sum(_.size)]
			};
		};
	};

	// The grand piano, hit four ways. A softer touch is a mellower sound, not only a quieter one.
	var pianos = [
		\grandpianoloud, "SplendidGrandPiano/Samples/FF *",
		\grandpiano, "SplendidGrandPiano/Samples/M[Ff] *",
		\grandpianosoft, "SplendidGrandPiano/Samples/Mp *",
		\grandpianosoftest, "SplendidGrandPiano/Samples/PP *"
	];
	// These call middle C c3.
	var pianoNote = { |file|
		var name = file.basename.findRegexp(" ([A-G])(#?)(-?[0-9])").flop[1];
		"C D EF G A B".find(name[1]) + name[2].size + (name[3].asInteger + 2 * 12)
	};

	// How loud a recording is, in a stretch given in seconds. 0 if it is shorter than that.
	var loudness = { |path, from, length|
		var file = SoundFile.openRead(path);
		var part = FloatArray.newClear((file.sampleRate * length).asInteger * file.numChannels);
		file.seek((file.sampleRate * from).asInteger);
		file.readData(part);
		file.close;
		if(part.isEmpty) { 0 } { part.squared.mean.sqrt }
	};
	// The guitar takes and the piano notes differ by up to 9 dB, so one note would jump out and the next sink.
	// This turns each one up or down, judged after its pick, to match the rest. It also leaves
	// out takes that pop: ones whose pick stands out more than in the smoothest take.
	var evenOut = { |name|
		var paths = library.buffers[name].collect(_.path);
		var levels = paths.collect { |path| loudness.(path, 0.06, 0.2) };
		var picks = paths.collect { |path, i|
			if(levels[i] > 0) { (loudness.(path, 0.02, 0.01) / levels[i]).ampdb } { 0 }
		};
		var heard = levels.select(_ > 0);
		if(heard.notEmpty) {
			// gain is a fourth power
			gains[name] = levels.collect { |level|
				if(level > 0) { (heard.ampdb.mean.dbamp / level) ** 0.25 } { 1 }
			};
			takes[name] = takes[name].collect { |choice|
				var smoothest = choice[1].collect { |i| picks[i] }.minItem;
				[choice[0], choice[1].select { |i| picks[i] <= (smoothest + 2) }]
			};
		};
	};

	var points = 32; // the most a bend can have
	var bendString = {
		var path = (~bend ? "0 0").asString.split($ ).collect(_.asFloat).clump(2);
		path = path ++ (path.last ! (points - path.size).max(0));
		~settled = path.last[0];
		~path = Env(path.flop[1], path.flop[0].differentiate.drop(1)).asArray;
		~instrument = format("dirt_string_%_%",
			library.buffers[~s][~n].numChannels, library.numChannels).asSymbol;
	};

	var pick = {
		var choices = takes[~s], choice, wanted;
		if(choices.notNil) {
			if(guitars.includes(~s) or: { pianos.includes(~s) } or: { ~s == \growlybass }) {
				wanted = 60 + (~note ? 0);
				choice = choices.minItem { |each| absdif(each[0], wanted) };
				~note = wanted - choice[0];
			} {
				choice = choices.clipAt(if(~n.isNumber) { ~n.asInteger } { 0 });
			};
			// The place in the song picks the take, so a drum and its room always match.
			~n = choice[1].wrapAt(((~cycle ? 0) * 48).round.asInteger.hash);
			if(~bend.notNil or: { ~vibrato.notNil }) { bendString.value };
			if(gains[~s].notNil) { ~gain = (~gain ? 1) * gains[~s][~n] };
		} {
			// SuperDirt only reports unknown sounds itself when there is no function like this.
			if(library.at(~s).isNil and: { SynthDescLib.at(~s).isNil }) { ~notFound.value };
		};
		nil // carry on as usual
	};
	var playString = {
		~server.value.sendMsg(\s_new, ~instrument, -1, 1, ~synthGroup,
			\out, ~out.asControlInput, \bufnum, ~buffer, \sustain, ~sustain, \begin, ~begin, \speed, ~speed,
			\freq, ~freq, \pan, ~pan, \path, $[, *(~path ++ [$], \vibrato, ~vibrato ? 0, \settled, ~settled])
		);
		true // SuperDirt has nothing left to play
	};

	// Plays a recording as one ringing string whose pitch can move.
	[1, 2].do { |channels|
		SynthDef(format("dirt_string_%_%", channels, library.numChannels), {
			|out, bufnum, sustain = 1, begin = 0, speed = 1, freq = 261.6255653, pan = 0, vibrato = 0, settled = 0|
			var path = EnvGen.kr(NamedControl.ir(\path, Env.newClear(points - 1).asArray));
			var depth = EnvGen.kr(Env([0, 0, 1], [settled + 0.2, 0.3])) * vibrato;
			// A finger can only add tension, so the pitch never goes below the note.
			var push = SinOsc.kr(5, -0.5pi).range(0, 1);
			var rate = (path + (push * depth)).midiratio * speed * (freq / 60.midicps);
			var sound = PlayBuf.ar(
				channels, bufnum, rate * BufRateScale.ir(bufnum), startPos: begin * BufFrames.ir(bufnum)
			);
			Out.ar(out, DirtPan.ar(sound, library.numChannels, pan));
		}).add;
	};

	library.fileExtensions = library.fileExtensions ++ ["flac"];
	drums.pairsDo { |name, path| load.(name, rusty ++ path ++ "/*", hardness.neg) };
	guitars.pairsDo { |name, path| load.(name, path, tuned.(name)) };
	pianos.pairsDo { |name, path| load.(name, path, pianoNote); if(takes[name].notNil) { evenOut.(name) } };
	sharp.keys.do { |name| if(takes[name].notNil) { evenOut.(name) } };
	load.(\growlybass, "karoryfer.growlybass/sustain/*_f_*", bassNote);
	load.(\deadstrings, "karoryfer.shinyguitar/Samples/electric/mute_strings[12]_*", { |file|
		file.basename.findRegexp("strings([0-9])")[1][1].asInteger
	});

	// SuperDirt calls this for every sound: once before it looks up the recording, and again,
	// with the recording in ~buffer, when it is about to play it.
	{
		if(~buffer.isNil) { pick.value } { if(~path.notNil) { playString.value } }
	}
}
