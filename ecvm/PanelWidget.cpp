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

#include "PanelWidget.hpp"
#include "ui_PanelWidget.h"

PanelWidget::PanelWidget(const URAL::CPU &ural) :
widget(*(new Ui::PanelWidget)),
_ural(ural)
{
	widget.setupUi(this);
	
	this->updateRegisters();
}

PanelWidget::~PanelWidget()
{
	delete &widget;
}

void PanelWidget::controlRegisterUpdated()
{
	this->widget.controlRegisterPanel->setValue(_ural.controlRegister().data);
}

void PanelWidget::updateRegisters()
{
    const auto s = _ural.snapshot();
    widget.controlRegisterPanel->setValue(s.control);
    widget.adderRegisterPanel->setValue(s.accumulator);
    widget.programCounterPanel->setValue(s.pc);
    widget.arithmUnitRegisterPanel->setValue(s.reg);
    widget.commandRegisterPanel->setValue(s.command);
    widget.commandDecoderPanel->setValue(s.decoder);
    widget.statusRegisterPanel->setValue(s.status);
    widget.modesPanel->setValue(s.status >> 8);
    widget.debugPanel->setValue(s.debug);
    using Stop = URAL::CPU::Stop;
    const bool mag = s.direction == URAL::CPU::Direction::Playback || s.direction == URAL::CPU::Direction::Record;
    widget.stopReasonsPanel->setValue(s.reason == Stop::Tape ? (mag ? 2 : 1) : 0);
    QString state;
    switch (s.reason) {
    case Stop::None: state = "Работа"; break;
    case Stop::Manual: state = "Остановка"; break;
    case Stop::Step: state = "Один такт"; break;
    case Stop::Address: state = "Остановка по адресу"; break;
    case Stop::Overflow: state = "Остановка по φ"; break;
    case Stop::Halt: state = "Команда 37"; break;
    case Stop::InvalidCommand: state = "Неизвестная команда"; break;
    case Stop::GroupStep: state = "Для групповой операции нажмите Пуск"; break;
    case Stop::WriteProtected: state = "Блокировка записи"; break;
    case Stop::Tape:
        switch (s.tapeError) {
        case URAL::TapeError::Unavailable: state = "Нет ленты"; break;
        case URAL::TapeError::MissingZone: state = "Зона не найдена"; break;
        case URAL::TapeError::ShortZone: state = "Недостаточно данных в зоне"; break;
        case URAL::TapeError::OddEnd: state = "Нечётный адрес полной ячейки"; break;
        case URAL::TapeError::Interlock: state = mag ? "Остановка при обращении к НМЛ" : "Остановка при обращении к НПЛ"; break;
        case URAL::TapeError::ReadOnly: state = "Запись на НМЛ запрещена"; break;
        case URAL::TapeError::TooLong: state = "Слишком длинная запись"; break;
        default: state = "Ошибка формата ленты";
        }
    }
    setWindowTitle("Урал — " + state);
}
