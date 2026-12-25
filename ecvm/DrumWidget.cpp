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

#include "DrumWidget.hpp"

#include <algorithm>

#include <QResizeEvent>
#include <QDebug>
#include <QMessageBox>

#include "delegates.hpp"
#include "../isa/names.hpp"

static QString decode(unsigned bits)
{
    return QString("%1%2 %3").arg(bits & 0400000 ? "-" : "")
        .arg(QString::fromUtf8(uralNames[(bits >> 12) & 31])).arg(bits & 07777,4,8,QChar('0'));
}

void DrumWidget::updateCommand()
{
    auto s = _cpu.snapshot();
    command->setText(QString("PC %1   F %2   %3 → %4  %5")
        .arg(s.pc,4,8,QChar('0')).arg(s.counter,4,8,QChar('0'))
        .arg(s.original,6,8,QChar('0')).arg(s.command,6,8,QChar('0')).arg(decode(s.command)));
}

DrumWidget::DrumWidget(URAL::CPU &cpu) :
_cpu(cpu), _format(URAL::OCT),
_drum(cpu.drum),
_position(0ul)
{
	widget.setupUi(this);
    auto open = new QPushButton(tr("Load drum image…"), this);
    open->setShortcut(QKeySequence::Open);
    connect(open, &QPushButton::clicked, this, &DrumWidget::loadRequested);
    widget.verticalLayout->insertWidget(0, open);
    command = new QLabel(this);
    command->setObjectName("commandPreview");
    widget.verticalLayout->insertWidget(1, command);
    widget.drumView->setColumnCount(4);
    widget.drumView->setHorizontalHeaderLabels({"00","01","00 →","01 →"});
    widget.drumView->horizontalHeader()->setSectionResizeMode(QHeaderView::Stretch);
    resize(560,height());
    updateCommand();
	
	widget.formatGroup->setId(widget.octSwitch, URAL::OCT);
	widget.formatGroup->setId(widget.binSwitch, URAL::BIN);

	widget.drumView->setItemDelegate(new NumberDelegate(18, _format, this));
}

DrumWidget::~DrumWidget()
{
}

void DrumWidget::resizeEvent(QResizeEvent *event)
{
	QWidget::resizeEvent(event);
	updateView();
}

void DrumWidget::setPosition(int newVal)
{
	qDebug() << __PRETTY_FUNCTION__ << newVal;
	this->_position = newVal & 03776;
    QSignalBlocker blocker(widget.drumScroll);
    widget.drumScroll->setValue(_position);
	this->updateView();
}

void DrumWidget::on_drumScroll_valueChanged(int value)
{
	qDebug() << __PRETTY_FUNCTION__ << value;
	this->setPosition(value);
}

void DrumWidget::on_formatGroup_idClicked(int newVal)
{
	Q_ASSERT((newVal == URAL::OCT) || (newVal == URAL::BIN));
	
	this->_format = URAL::Format(newVal);
	widget.drumView->setItemDelegate(new NumberDelegate(18, _format, this));
	this->updateView();
}

void DrumWidget::on_drumView_cellChanged(int row, int col)
{
	if (col >= 2) return;
    bool ok;
	uint	data;
	size_t	wordNumber;
	
	data = this->widget.drumView->item(row, col)->text().toUInt(&ok,
	    int(this->_format));
	if (!ok || data > 0777777) { updateView(); return; }
    QSignalBlocker block(widget.drumView);
    widget.drumView->item(row,col+2)->setText(decode(data));
    wordNumber = this->_position / 2 + row;
	
	if (col == 0)
		this->_drum[wordNumber].halfWords.most = data;
	else if (col == 1)
		this->_drum[wordNumber].halfWords.least = data;
	else
		qWarning() << u8"Недопустимый номер столбца" << col;
}

void DrumWidget::on_clearButton_clicked()
{
    if (QMessageBox::question(this, "Очистка ОЗУ", "Очистить все ячейки магнитного барабана?",
                              QMessageBox::Yes | QMessageBox::No, QMessageBox::No) == QMessageBox::Yes) {
        std::fill_n(_drum, URAL::drumWordsNumber, URAL::Word_t{});
		this->updateView();
	}
}

void DrumWidget::updateView()
{
	updateCommand();
    size_t rowCount;
	QTableWidgetItem	*item;
	
	this->widget.drumView->blockSignals(true);
	
	this->widget.drumView->setRowCount(1);	
	rowCount = std::max(1, widget.drumView->viewport()->height() / std::max(1,widget.drumView->rowHeight(0)));

	if (this->_position + 2*rowCount > 2046)
		rowCount = (2048-this->_position) / 2;
	
	this->widget.drumView->setRowCount(rowCount);
	for (size_t i=0; i<rowCount; ++i) {
		size_t wordIndex = _position / 2 + i;
		
		item = new QTableWidgetItem(QString("0").append(
		    QString::number(this->_position + 2*i, 8)));
		this->widget.drumView->setVerticalHeaderItem(i, item);

        item = new QTableWidgetItem(formatValue(_drum[wordIndex][1].data));
		this->widget.drumView->setItem(i, 0, item);
		
        item = new QTableWidgetItem(formatValue(_drum[wordIndex][2].data));
		this->widget.drumView->setItem(i, 1, item);
        for (int j=0; j<2; ++j) {
            item = new QTableWidgetItem(decode(_drum[wordIndex][1+j].data));
            item->setFlags(item->flags() & ~Qt::ItemIsEditable);
            widget.drumView->setItem(i, 2+j, item);
        }
	}
	
	this->widget.drumView->blockSignals(false);
}

QString DrumWidget::formatValue(quint64 val)
{
    QString result = QString::number(val, int(this->_format));
    switch (this->_format) {
    case URAL::BIN:
        while (result.length() < 18)
            result.prepend('0');
        break;
    case URAL::OCT:
        while (result.length() < 6)
            result.prepend('0');
        break;
    default:
	    break;
    }
    return (result);
}
