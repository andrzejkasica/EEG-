# PC tests, no hardware needed: make -C firmware/tests
CFLAGS = -std=gnu11 -g -Wall -Wextra -fsanitize=address,undefined -Imock -I../Core/Inc
SRC = ../Core/Src
DEPS = $(wildcard mock/*.h ../Core/Inc/*.h)

test: build/test_ads1299 build/test_usb_stream
	./build/test_ads1299
	./build/test_usb_stream build/stream.bin > build/dropped.txt
	python3 check_frames.py build/stream.bin $$(cat build/dropped.txt)
	python3 ../../software/acquisition/test_framing.py

build/test_ads1299: test_ads1299.c $(SRC)/ads1299.c $(DEPS)
build/test_usb_stream: test_usb_stream.c $(SRC)/usb_stream.c $(SRC)/eeg_frame.c $(DEPS)
build/%:
	@mkdir -p build
	$(CC) $(CFLAGS) $(filter %.c,$^) -o $@
.PHONY: test
