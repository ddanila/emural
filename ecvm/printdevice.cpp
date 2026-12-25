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

#include "printdevice.hpp"
#include "ui_printdevice.h"

QtPrintDevice::QtPrintDevice(QWidget *parent) :
    QWidget(parent), ui(*new Ui::PrintDevice)
{
    ui.setupUi(this);
    _timer.setInterval(640);
    connect(&_timer, &QTimer::timeout, this, &QtPrintDevice::printBuffer);
}

QtPrintDevice::~QtPrintDevice()
{
    delete &ui;
}

void QtPrintDevice::setMode(bool enabled)
{
    _panelOctal = enabled;
}

void QtPrintDevice::enqueue(QString line)
{
    _pending.enqueue(line);
    if (!_timer.isActive())
        _timer.start();
}

void QtPrintDevice::printBuffer()
{
    ui.textArea->append("<pre>" + _pending.dequeue().toHtmlEscaped() + "</pre>");
    if (_pending.empty())
        _timer.stop();
}

void QtPrintDevice::on_addCommentButton_clicked()
{
	ui.textArea->append(QString("<p><em>").append(ui.commentLine->text().toHtmlEscaped()).append(
	    "</em></p>"));
}

void QtPrintDevice::on_counterResetButton_clicked()
{
	_counter = 0;
}

void QtPrintDevice::on_groupModeSwitch_toggled(bool newVal)
{
	_groupCount = newVal;
}

QString QtPrintDevice::prefix()
{
    return _groupCount ? QString("    ") : QString("%1").arg(++_counter, 4, 10, QChar('0'));
}

void QtPrintDevice::printWord(URAL::Word_t word)
{
    enqueue("    " + wordToString(word));
}

void QtPrintDevice::printCommand(quint16 addr, URAL::HalfWord_t command)
{
    enqueue(QString("%1    ").arg(addr, 4, 8, QChar('0')) + commandToString(command));
}

void QtPrintDevice::printTraceCommand(quint16 address, URAL::HalfWord_t h)
{
    const QString sign = h.command.indexFlag ? "-" : " ";
    const auto digits = quint64(h.data & 0377777) << 18;
    enqueue(QString("%1    ").arg(address, 4, 8, QChar('0')) + sign +
            QString::number(digits, 8).rightJustified(12, '0'));
}

void QtPrintDevice::printTraceWord(URAL::Word_t w)
{
    enqueue("         " + QString::number(w.data, 8).rightJustified(12, '0'));
}

void QtPrintDevice::printResult(URAL::Word_t word)
{
    enqueue(prefix() + "    " + wordToString(word));
}

void QtPrintDevice::lineFeed()
{
    enqueue(prefix());
}

QString QtPrintDevice::wordToString(URAL::Word_t word)
{
	QString         buf;

	if (_panelOctal || ui.printModeSwitch->isChecked()) {
		buf.append(QString::number(word.triplets.t12));
		buf.append(QString::number(word.triplets.t11));
		buf.append(QString::number(word.triplets.t10));
		buf.append(QString::number(word.triplets.t9));
		buf.append(QString::number(word.triplets.t8));
		buf.append(QString::number(word.triplets.t7));
		buf.append(' ');
		buf.append(QString::number(word.triplets.t6));
		buf.append(QString::number(word.triplets.t5));
		buf.append(QString::number(word.triplets.t4));
		buf.append(QString::number(word.triplets.t3));
		buf.append(QString::number(word.triplets.t2));
		buf.append(QString::number(word.triplets.t1));
	} else {
		if (word.dPrec.sign())
			buf.append('-');
		else
			buf.append(' ');
		buf.append(QString::number(word.quartets.q9 % 10));
		buf.append(QString::number(word.quartets.q8 % 10));
		buf.append(QString::number(word.quartets.q7 % 10));
		buf.append(QString::number(word.quartets.q6 % 10));
		buf.append(QString::number(word.quartets.q5 % 10));
		buf.append(QString::number(word.quartets.q4 % 10));
		buf.append(QString::number(word.quartets.q3 % 10));
		buf.append(QString::number(word.quartets.q2 % 10));
		buf.append(QString::number(word.quartets.q1 * 2 % 10));
	}

	return (buf);
}

QString QtPrintDevice::commandToString(URAL::HalfWord_t command)
{
	QString buf;

	if (command.command.indexFlag)
		buf.append('-');
	else
		buf.append(' ');

	buf.append(QString::number((command.command.opCode >> 3) & 7));
	buf.append(QString::number(command.command.opCode & 7));
	buf.append(' ');
	buf.append(QString::number(command.triplets.t4));
	buf.append(QString::number(command.triplets.t3));
	buf.append(QString::number(command.triplets.t2));
	buf.append(QString::number(command.triplets.t1));

	return (buf);
}
