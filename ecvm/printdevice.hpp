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

#ifndef PRINTDEVICE_HPP
#define PRINTDEVICE_HPP

#include "ural_cpu.hpp"

#include <QWidget>
#include <QMetaType>
#include <QTimer>
#include <QQueue>

Q_DECLARE_METATYPE(URAL::Word_t);
Q_DECLARE_METATYPE(URAL::HalfWord_t);

namespace Ui {
class PrintDevice;
}

/**
 * @brief Qt6-реализация цифрового печатающего устройства
 */
class QtPrintDevice : public QWidget, public URAL::IPrintDevice
{
	Q_OBJECT

public:

	QtPrintDevice(QWidget *parent = 0);
	~QtPrintDevice();

	bool busy() const { return !_pending.empty(); }
	void printWord(URAL::Word_t) override;
	void printCommand(quint16, URAL::HalfWord_t) override;
    void printTraceCommand(quint16, URAL::HalfWord_t) override;
    void printTraceWord(URAL::Word_t) override;
	void printResult(URAL::Word_t) override;
	void lineFeed() override;

public slots:

	void setMode(bool);

private slots:

	void printBuffer();
	void on_addCommentButton_clicked();
	void on_groupModeSwitch_toggled(bool);
	void on_counterResetButton_clicked();

private:

	QString wordToString(URAL::Word_t);
	QString commandToString(URAL::HalfWord_t);

    Ui::PrintDevice &ui;
    bool _panelOctal = false;
    quint16 _counter = 0;
    bool _groupCount = false;
    QQueue<QString> _pending;
    QTimer _timer;
    QString prefix();
    void enqueue(QString);
};

#endif
