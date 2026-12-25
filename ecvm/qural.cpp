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

#include "qural.hpp"

// All panel actions run on the GUI thread between bounded machine tacts.
URALWrapper::URALWrapper(URAL::CPU &cpu, QtPrintDevice &printer) :
    _ural(cpu), _printer(printer)
{
    _timer.setTimerType(Qt::PreciseTimer);
    connect(&_timer, &QTimer::timeout, this, &URALWrapper::timerSignaled);
}

void URALWrapper::singleStep()
{
    _timer.stop();
    _ural.singleStep();
    emit tactFinished();
    emit stopped();
}

void URALWrapper::start()
{
    _ural.start();
    _timer.start(10);
}

void URALWrapper::stop()
{
    _timer.stop();
    _ural.stop();
    emit stopped();
}

void URALWrapper::timerSignaled()
{
    if (_printer.busy()) return;
    if (!_ural.tact()) {
        _timer.stop();
        emit stopped();
    }
    emit tactFinished();
}
