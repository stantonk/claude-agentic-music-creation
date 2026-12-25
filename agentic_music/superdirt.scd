// Starts SuperDirt. Based on superdirt_startup.scd from SuperDirt v1.7.4.
s.options.numBuffers = 1024 * 256;
s.options.memSize = 8192 * 32;
s.options.numWireBufs = 2048;
s.options.maxNodes = 1024 * 32;
s.options.numOutputBusChannels = 2;
s.options.numInputBusChannels = 0;
// SuperCollider opens an input device even with no input channels. A microphone would
// put Bluetooth headphones into low-quality call mode, so name a device without one.
s.options.inDevice = ServerOptions.outDevices.detect { |name|
	ServerOptions.inDevices.includesEqual(name).not
};
s.latency = 0.3;
~loadInstruments = (thisProcess.nowExecutingPath.dirname +/+ "instruments.scd").load;
~synths = (thisProcess.nowExecutingPath.dirname +/+ "synths.scd").load;
~channelEffects = (thisProcess.nowExecutingPath.dirname +/+ "channel_effects.scd").load;
~finish = (thisProcess.nowExecutingPath.dirname +/+ "finish.scd").load;
s.waitForBoot {
	~dirt = SuperDirt(2, s);
	~dirt.loadSoundFiles;
	// Folders such as RolandTR909/rolandtr909-bd become names such as rolandtr909bd.
	~dirt.loadSoundFiles(
		Quarks.folder +/+ "tidal-drum-machines/machines/*/*",
		namingFunction: { |path| path.basename.replace("-", "") }
	);
	~pickTake = ~loadInstruments.(
		~dirt.soundLibrary, Platform.userAppSupportDir +/+ "real-instruments"
	);
	~channelEffects.(2).do(_.add);
	~synths.(2).do(_.add);
	~finish.(2, Bus.control(s, 1).index).do(_.add);
	s.sync; // wait for the samples, so the first pattern is heard
	~dirt.start(57120, 0 ! 12);
	~dirt.orbits.do { |orbit|
		orbit.set(
			\diversion, ~pickTake, \squash, 0,
			\neckpickup, 0, \screamer, 0, \klon, 0,
			\guitaramp, 0, \imperial, 0, \ampvolume, 0.5,
			\lowcut, 0, \place, 0
		);
		orbit.globalEffects = [
			GlobalDirtEffect(\dirt_squash, [\squash]),
			GlobalDirtEffect(\dirt_neckpickup, [\neckpickup]),
			GlobalDirtEffect(\dirt_screamer, [\screamer]),
			GlobalDirtEffect(\dirt_klon, [\klon]),
			GlobalDirtEffect(\dirt_guitaramp, [\guitaramp, \ampvolume]),
			GlobalDirtEffect(\dirt_imperial, [\imperial, \ampvolume]),
			GlobalDirtEffect(\dirt_lowcut, [\lowcut]),
			GlobalDirtEffect(\dirt_place, [\place])
		] ++ orbit.globalEffects;
		orbit.initNodeTree;
	};
	~dirt.orbits[0].set(\finish, 0);
	~dirt.orbits[0].globalEffects = ~dirt.orbits[0].globalEffects.add(
		GlobalDirtEffect(\dirt_finish, [\finish])
	);
	~dirt.orbits[0].initNodeTree;
	Synth.tail(RootNode(s), \finish);
};
