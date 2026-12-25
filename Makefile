CXXFLAGS ?= -O2
build/ural-run: tools/ural-run.cpp ecvm/ural_cpu.cpp libural/ural.cpp ecvm/image.hpp ecvm/ural_cpu.hpp libural/ural.hpp libural/fixed_coding.hpp
	mkdir -p build
	$(CXX) -std=c++17 -Wall -Wextra $(CXXFLAGS) -Ilibural -Iecvm $(filter %.cpp,$^) -o $@

.PHONY: test
test:
	./tests/manual.sh

.PHONY: log32 test-library-extended
log32: build/ural-run
	python3 tools/smolnikov.py 200000000000 100000000000 -o build/log32.mem
	python3 tools/smolnikov.py 200000000000 100000000000 -o build/log32.upt
	build/ural-run build/log32.mem --trace build/log32.trace
	build/ural-run build/log32.upt

test-library-extended: build/ural-run
	python3 tests/library.py build/ural-run --extended
