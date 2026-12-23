# PC tests, no hardware needed: make -C firmware/tests
CFLAGS = -std=gnu11 -g -Wall -Wextra -fsanitize=address,undefined -Imock -I../Core/Inc

test: test_ads1299.c ../Core/Src/ads1299.c ../Core/Inc/ads1299.h $(wildcard mock/*.h)
	@mkdir -p build
	$(CC) $(CFLAGS) test_ads1299.c ../Core/Src/ads1299.c -o build/test_ads1299
	./build/test_ads1299
.PHONY: test
