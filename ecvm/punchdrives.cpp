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

#include "punchdrives.hpp"

#include <QDebug>
#include <ctime>

#include "ui_punchtapewidget.h"

QtPunchDrive::QtPunchDrive() :
	widget(*(new Ui::PunchTapeWidget)),
	_tapeModel(*(new TapeTableModel(*this)))
{
	widget.setupUi(this);
	widget.tapeView->setModel(&_tapeModel);
}

QtPunchDrive::~QtPunchDrive()
{
	delete &_tapeModel;
	delete &widget;
}

void QtPunchDrive::on_loadTapeButton_clicked()
{
    if (loadTapeFromFile()) refresh();
}

void QtPunchDrive::refresh()
{
    _tapeModel.updateData();
}

QtPunchDrive::TapeTableModel::TapeTableModel(QtPunchDrive &owner) :
	_owner(owner)
{
}

int QtPunchDrive::TapeTableModel::rowCount(const QModelIndex&) const
{
	return (_owner._tape.tapeData().size());
}

int QtPunchDrive::TapeTableModel::columnCount(const QModelIndex&) const
{
	return (2);
}

QVariant QtPunchDrive::TapeTableModel::data(const QModelIndex &index, int role) const
{
	Q_ASSERT(index.row() < _owner._tape.tapeData().size());

	if (role != Qt::DisplayRole)
		return (QVariant());
	switch (index.column()) {
	case int(ZONE) :
		if (_owner._tape.tapeData()[index.row()].data[1] == 2)
			return (QString::fromUtf8(u8"З"));
		else if (_owner._tape.tapeData()[index.row()].data[1] == 4)
			return ('-');
		break;
	case int(NUMBER) : {
		QString res;
		for (size_t i=2; i<11; ++i)
			res.append(QString::number(
			    _owner._tape.tapeData()[index.row()].data[i]));
		return (res);
	}
		break;
	default:
		qWarning() << QString::fromUtf8(u8"Неизвестная графа");
	}
	return (QVariant());
}

QVariant QtPunchDrive::TapeTableModel::headerData(int section,
    Qt::Orientation orientation, int role) const
{
	if (role != Qt::DisplayRole)
		return (QVariant());

	if (orientation == Qt::Horizontal) {
		if (section == ZONE)
			return (QString::fromUtf8(u8"Зона/знак"));
		else if (section == NUMBER)
			return (QString::fromUtf8(u8"Значение"));
	}

	return (QVariant());
}
