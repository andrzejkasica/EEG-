# PC tests, no hardware needed: make -j4 -C firmware/tests
CFLAGS = -std=gnu11 -g -Wall -Wextra -fsanitize=address,undefined -Imock -I../Core/Inc
SRC = ../Core/Src
PC = ../../software/acquisition
DEPS = $(wildcard mock/*.h ../Core/Inc/*.h) sim_ads1299.h

test: driver usb task framing receiver
driver: build/test_ads1299
	./build/test_ads1299
usb: build/test_usb_stream
	./build/test_usb_stream build/stream.bin > build/dropped.txt
	python3 check_frames.py build/stream.bin $$(cat build/dropped.txt)
task: build/test_ads_task
	./build/test_ads_task build/task.bin
	python3 check_task.py build/task.bin
framing:
	python3 $(PC)/test_framing.py
receiver:
	python3 $(PC)/test_receiver.py

build/test_ads1299: test_ads1299.c $(SRC)/ads1299.c $(DEPS)
build/test_usb_stream: test_usb_stream.c $(SRC)/usb_stream.c $(SRC)/eeg_frame.c $(DEPS)
build/test_ads_task: test_ads_task.c $(addprefix $(SRC)/,ads_task.c ads_command.c ads1299.c usb_stream.c eeg_frame.c) $(DEPS)
build/%:
	@mkdir -p build
	$(CC) $(CFLAGS) $(filter %.c,$^) -o $@
.PHONY: test driver usb task framing receiver
