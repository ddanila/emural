CXXFLAGS ?= -O2
build/ural-run: tools/ural-run.cpp ecvm/ural_cpu.cpp libural/ural.cpp ecvm/image.hpp ecvm/ural_cpu.hpp libural/ural.hpp libural/fixed_coding.hpp
	mkdir -p build
	$(CXX) -std=c++17 -Wall -Wextra $(CXXFLAGS) -Ilibural -Iecvm $(filter %.cpp,$^) -o $@

.PHONY: test
test:
	./tests/manual.sh

.PHONY: test-qt
test-qt:
	./tests/qt.sh
