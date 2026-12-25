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

#pragma once

#include "DrumWidget.hpp"
#include "image.hpp"
#include "magnetic.hpp"
#include <QFileDialog>
#include <QMessageBox>
#include <fstream>
#include "PultWIdget.hpp"
#include "PanelWidget.hpp"
#include "AuxControlsWidget.hpp"
#include "printdevice.hpp"
#include "ural_cpu.hpp"
#include "qural.hpp"
#include "punchdrives.hpp"

// A single event loop owns the machine and all views. Declaration order
// keeps the devices alive until after the CPU and panels are destroyed.
struct Console {
    QtPrintDevice printer;
    QtPunchDrive drive;
    URAL::MagneticTape medium;
    URAL::CPU cpu{printer, drive.tape()};
    MagneticDrive magnetic{cpu, medium};
    DrumWidget drum{cpu};
    PultWIdget panel{cpu};
    PanelWidget lamps{cpu};
    AuxControlsWidget controls{cpu};
    URALWrapper runner{cpu, printer};

    Console()
    {
        auto reopen = new QPushButton("Магнитная лента", &drive);
        drive.layout()->addWidget(reopen);
        QObject::connect(reopen, &QPushButton::clicked, &magnetic, &QWidget::show);
        QObject::connect(&runner, &URALWrapper::tactFinished, &magnetic, &MagneticDrive::refresh);
        QObject::connect(&runner, &URALWrapper::stopped, &magnetic, &MagneticDrive::refresh);
        QObject::connect(&panel, &PultWIdget::regsUpdated, &magnetic, &MagneticDrive::refresh);
        QObject::connect(&drum, &DrumWidget::loadRequested, &drum, [this] {
            auto path = QFileDialog::getOpenFileName(&drum, "Load drum image", {}, "Ural (*.mem)");
            if (path.isEmpty()) return;
            try {
                std::ifstream input(path.toStdString());
                ural_image::Image image(input);
                if (QMessageBox::question(&drum, "Load drum image", "Replace the entire drum and reset the CPU?",
                        QMessageBox::Yes | QMessageBox::No, QMessageBox::No)==QMessageBox::Yes)
                    load(image);
            } catch (const std::exception &e) {
                QMessageBox::warning(&drum, "Load drum image", e.what());
            }
        });
        QObject::connect(&runner, &URALWrapper::tactFinished, &drum, &DrumWidget::updateCommand);
        QObject::connect(&controls, &AuxControlsWidget::controlRegisterAddressChanged,
                         &lamps, &PanelWidget::controlRegisterUpdated);
        QObject::connect(&controls, &AuxControlsWidget::indicatorsChanged,
                         &lamps, &PanelWidget::updateRegisters);
        QObject::connect(&controls, &AuxControlsWidget::printMode,
                         &printer, &QtPrintDevice::setMode);
        QObject::connect(&panel, &PultWIdget::regsUpdated, &lamps, &PanelWidget::updateRegisters);
        QObject::connect(&panel, &PultWIdget::regsUpdated, &drum, &DrumWidget::updateView);
        QObject::connect(&panel, &PultWIdget::singleStep, &runner, &URALWrapper::singleStep);
        QObject::connect(&panel, &PultWIdget::start, &runner, &URALWrapper::start);
        QObject::connect(&panel, &PultWIdget::stop, &runner, &URALWrapper::stop);
        QObject::connect(&runner, &URALWrapper::stopped, &drum, &DrumWidget::updateView);
        QObject::connect(&runner, &URALWrapper::stopped, &lamps, &PanelWidget::updateRegisters);
        QObject::connect(&runner, &URALWrapper::tactFinished, &lamps, &PanelWidget::updateRegisters);
    }

    void load(const ural_image::Image &image)
    {
        image.install(cpu);
        runner.stop();
        drum.setPosition(image.entry);
        lamps.updateRegisters();
    }

    void show()
    {
        drum.show();
        lamps.show();
        controls.show();
        printer.show();
        drive.show();
        magnetic.show();
        panel.show();
    }
};
