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

#include "qcommon.hpp"

#include <QFileDialog>
#include <QMessageBox>
#include <fstream>

bool TapeLoader::loadTapeFromFile()
{
    const auto name = QFileDialog::getOpenFileName(nullptr, "Выбор файла перфоленты",
                                                   QDir::homePath(), "*.upt");
    if (name.isEmpty()) return false;
    std::ifstream input(name.toStdString());
    auto error = _tape.load(input);
    if (error == URAL::TapeError::None) return true;
    QMessageBox::warning(nullptr, "Перфолента", error == URAL::TapeError::Malformed
        ? "Неверный формат перфоленты" : "Файл пуст или недоступен");
    return false;
}
