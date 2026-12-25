#pragma once

#include "ural_cpu.hpp"
#include <QCheckBox>
#include <QCloseEvent>
#include <QFileDialog>
#include <QLabel>
#include <QMessageBox>
#include <QPushButton>
#include <QSaveFile>
#include <QVBoxLayout>
#include <fstream>
#include <sstream>

// The console owns the medium independently of the view and CPU reset.
class MagneticDrive : public QWidget {
    URAL::CPU &cpu;
    URAL::MagneticTape &medium;
    bool mounted = false;
    QString filename;
    QLabel title, activity;
    QPushButton create{"Новая"}, open{"Открыть"}, save{"Сохранить как…"}, eject{"Извлечь"};
    QCheckBox protect{"Защита от записи"};

    bool locked() const {
        auto s = cpu.snapshot();
        using Phase = URAL::CPU::Phase;
        return s.reason == URAL::CPU::Stop::None || s.phase == Phase::Transfer ||
               s.phase == Phase::Select;
    }
    bool saveAs() {
        auto path = QFileDialog::getSaveFileName(this, "Сохранить ленту", filename, "Ural (*.umt)");
        if (path.isEmpty()) return false;
        if (saveFile(path)) return true;
        QMessageBox::warning(this, "НМЛ", "Не удалось сохранить ленту");
        return false;
    }
    bool release() {
        if (locked()) return false;
        if (!mounted || !medium.modified()) return true;
        auto answer = QMessageBox::question(this, "НМЛ", "Сохранить изменения на ленте?",
                       QMessageBox::Save | QMessageBox::Discard | QMessageBox::Cancel, QMessageBox::Cancel);
        return answer == QMessageBox::Discard || (answer == QMessageBox::Save && saveAs());
    }
    void attach(const QString &name) {
        mounted = true;
        filename = name;
        cpu.setMagnetic(&medium);
        protect.setChecked(!medium.canWrite());
        refresh();
    }
    void closeEvent(QCloseEvent *event) override {
        if (!mounted || unload()) event->accept();
        else event->ignore();
    }
public:
    MagneticDrive(URAL::CPU &machine, URAL::MagneticTape &tape) : cpu(machine), medium(tape) {
        setWindowTitle("Урал — магнитная лента");
        auto layout = new QVBoxLayout(this);
        layout->addWidget(&title);
        layout->addWidget(&activity);
        auto buttons = new QHBoxLayout;
        for (auto *button : {&create, &open, &save, &eject}) buttons->addWidget(button);
        layout->addLayout(buttons);
        layout->addWidget(&protect);
        protect.setObjectName("mediaProtect");
        create.setObjectName("blankTape");
        eject.setObjectName("ejectTape");
        activity.setObjectName("magneticStatus");
        connect(&protect, &QCheckBox::toggled, this, [this](bool on) { medium.setWritable(!on); });
        connect(&create, &QPushButton::clicked, this, [this] {
            if (!release()) return;
            medium.blank();
            attach({});
        });
        connect(&open, &QPushButton::clicked, this, [this] {
            auto path = QFileDialog::getOpenFileName(this, "Магнитная лента", {}, "Ural (*.umt)");
            if (!path.isEmpty() && !mount(path))
                QMessageBox::warning(this, "НМЛ", "Лента не загружена");
        });
        connect(&save, &QPushButton::clicked, this, [this] { saveAs(); });
        connect(&eject, &QPushButton::clicked, this, [this] { unload(); });
        refresh();
    }
    bool unload() {
        if (!release() || !cpu.setMagnetic(nullptr)) return false;
        mounted = false;
        filename.clear();
        refresh();
        return true;
    }
    bool mount(const QString &path) {
        if (!release()) return false;
        std::ifstream input(path.toStdString());
        if (!input || medium.load(input) != URAL::TapeError::None) return false;
        attach(path);
        return true;
    }
    bool saveFile(const QString &path) {
        if (!mounted || locked()) return false;
        std::ostringstream data;
        if (!medium.save(data)) return false;
        auto bytes = QByteArray::fromStdString(data.str());
        QSaveFile file(path);
        if (!file.open(QIODevice::WriteOnly) || file.write(bytes) != bytes.size() || !file.commit())
            return false;
        medium.markSaved();
        filename = path;
        refresh();
        return true;
    }
    void refresh() {
        auto s = cpu.snapshot();
        bool available = !locked();
        open.setEnabled(available);
        create.setEnabled(available);
        save.setEnabled(available && mounted && medium.count());
        eject.setEnabled(available && mounted);
        protect.setEnabled(available && mounted);
        title.setText(mounted ? QString("%1%2  ·  Зон %3").arg(filename.isEmpty() ? "Новая лента" :
            QFileInfo(filename).fileName(), medium.modified() ? " *" : "").arg(medium.count()) : "Нет ленты");
        title.setToolTip(filename);
        using D = URAL::CPU::Direction;
        if (s.direction == D::Record || s.direction == D::Playback)
            activity.setText(QString("%1  ·  %2  ·  %3  ·  %4 / %5")
                .arg(s.direction == D::Record ? "Запись" : "Чтение",
                     s.head ? "Нижняя" : "Верхняя")
                .arg(s.zone, 4, 8, QChar('0')).arg(s.transferred).arg(s.total));
        else activity.setText("Ожидание");
    }
};
