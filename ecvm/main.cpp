/*
 * This file is part of EMURAL - emulator for Ural computer from 1950s
 * Copyright (C) 2015-2024 Andrey V. Skvortsov <starling13@gmail.com>
 *
 * EMURAL is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <http://www.gnu.org/licenses/>.
 */

#include <QApplication>
#include <fstream>
#include <iostream>
#include "console.hpp"

int main(int argc, char **argv)
{
    QApplication app(argc, argv);
    std::ofstream trace;
    Console machine;
    if (argc == 3 && std::string(argv[1]) == "--trace") {
        trace.open(argv[2]);
        if (!trace) {
            std::cerr << "Cannot open trace output\n";
            return 1;
        }
        machine.cpu.setTrace(&trace);
    }
    machine.show();
    return app.exec();
}
