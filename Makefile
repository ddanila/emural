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
.PHONY: pfk test-pfk historical test-historical
pfk: build/ural-run
	python3 tools/pfk.py log32 -o build/pfk-log32
	build/ural-run build/pfk-log32.mem
	build/ural-run build/pfk-log32.upt --magnetic build/pfk-log32.umt --trace build/pfk-log32.trace
	python3 tools/pfk_trace.py build/pfk-log32.trace

test-pfk: build/ural-run
	python3 tests/pfk_jobs.py build/ural-run

historical: build/ural-run
	python3 tools/historical.py build/historical
	build/ural-run build/historical/euler.upt

test-historical: build/ural-run
	python3 tests/historical_jobs.py build/ural-run
	python3 tests/address_language.py build/ural-run

.PHONY: books
books:
	reference/ocr/vision-env/bin/python reference/books_ocr.py
	python3 reference/books.py --build
	python3 reference/books.py --local

.PHONY: test-standard
test-standard: test-pfk
	python3 tests/standard_jobs.py build/ural-run

.PHONY: test-magnetic library-tape historical-loader test-historical-loader
test-magnetic: build/ural-run
	python3 tests/magnetic.py build/ural-run

library-tape: build/ural-run
	python3 tools/library_tape.py build/media
	@set -e; for variant in printed runnable; do \
		build/ural-run build/media/record-$$variant.upt --magnetic-write --dump-magnetic build/media/$$variant-cpu.umt; \
		cmp build/media/$$variant.umt build/media/$$variant-cpu.umt; \
	done

historical-loader: library-tape
	build/ural-run build/media/loader.upt --magnetic build/media/runnable-cpu.umt --resume-at 0005 --resume-at 3720 --dump-drum build/media/loaded.mem --trace build/media/loader.trace
	build/ural-run build/media/demo.upt --magnetic build/media/runnable-cpu.umt --resume-at 0005

test-historical-loader: build/ural-run
	python3 tests/library_loader.py build/ural-run

.PHONY: era era-native era-float era-demo test-era test-era-extended
era:
	python3 tools/era.py build examples/era/demo.era -o build/era
era-native: build/ural-run
	python3 tools/era.py build examples/era/demo.era -o build/era --verify build/ural-run
era-float: build/ural-run
	python3 tools/era.py build examples/era/polynomial.era --data examples/era/polynomial.asm -o build/era-float --verify build/ural-run
	build/ural-run build/era-float/reload.upt --magnetic build/era-float/native.umt
era-demo: era-native era-float
	python3 tools/era.py build examples/era/sqrt.era --data examples/era/sqrt.asm --routine sqrt@1200 -o build/era-sqrt --verify build/ural-run
	build/ural-run build/era-sqrt/reload.upt --magnetic build/era-sqrt/native.umt
	build/ural-run build/era/reload.upt --magnetic build/era/native.umt
test-era: build/ural-run
	python3 tests/era_jobs.py build/ural-run
test-era-extended: build/ural-run
	python3 tests/era_jobs.py build/ural-run --extended

.PHONY: era-apps era-lookup era-sigma era-production test-era-apps test-era-apps-extended
era-apps: era-square era-schedule era-linear era-weights era-lookup era-sigma era-production
era-lookup era-sigma era-production: era-%: build/ural-run
	python3 tools/era_apps.py $* -o build/era-apps/$*
test-era-apps: build/ural-run
	python3 tests/chapter7.py build/ural-run
	python3 tests/era_applications.py build/ural-run
test-era-apps-extended: build/ural-run
	python3 tests/era_applications.py build/ural-run --extended
	python3 tests/chapter7.py build/ural-run --extended

.PHONY: era-linear era-weights test-era-overlays test-era-chapter7
era-weights: build/ural-run
	python3 tools/era_apps.py weights -o build/era-apps/weights
	python3 tools/era_apps.py weights --data examples/era/apps/weights/symmetric.json -o build/era-apps/symmetric
test-era-overlays: build/ural-run
	python3 tests/chapter7.py build/ural-run --overlays
test-era-chapter7: test-era-apps test-era-exercises
era-linear: build/ural-run
	python3 tools/era_apps.py linear -o build/era-apps/linear
.PHONY: era-schedule
era-schedule: build/ural-run
	python3 tools/era_apps.py schedule -o build/era-apps/schedule
.PHONY: era-square
era-square: build/ural-run
	python3 tools/era_apps.py square -o build/era-apps/square

.PHONY: era-exercise era-exercises test-era-exercises test-era-exercises-extended
E ?= 01
era-exercise: build/ural-run
	python3 tools/era_exercises.py E$(E) -o build/exercises/E$(E)/default
era-exercises: build/ural-run era-apps
	python3 tools/era_exercises.py all -o build/exercises
	python3 tools/era_workbook.py
test-era-exercises: build/ural-run
	python3 tests/exercises.py build/ural-run
test-era-exercises-extended: build/ural-run
	python3 tests/exercises.py build/ural-run --extended
