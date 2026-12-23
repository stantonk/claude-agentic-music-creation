// Starts SuperDirt. Based on superdirt_startup.scd from SuperDirt v1.7.4.
s.options.numBuffers = 1024 * 256;
s.options.memSize = 8192 * 32;
s.options.numWireBufs = 2048;
s.options.maxNodes = 1024 * 32;
s.options.numOutputBusChannels = 2;
s.options.numInputBusChannels = 0; // never open the microphone
s.latency = 0.3;
s.waitForBoot {
	~dirt = SuperDirt(2, s);
	~dirt.loadSoundFiles;
	// Folders such as RolandTR909/rolandtr909-bd become names such as rolandtr909bd.
	~dirt.loadSoundFiles(
		Quarks.folder +/+ "tidal-drum-machines/machines/*/*",
		namingFunction: { |path| path.basename.replace("-", "") }
	);
	s.sync; // wait for the samples, so the first pattern is heard
	~dirt.start(57120, 0 ! 12);
};
