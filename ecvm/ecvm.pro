#-------------------------------------------------
#
# Project created by QtCreator 2015-11-10T14:20:26
#
#-------------------------------------------------

QT       += core gui
CONFIG += c++17

greaterThan(QT_MAJOR_VERSION, 4): QT += widgets

TARGET = emural
TEMPLATE = app

INCLUDEPATH += ../libural

SOURCES += main.cpp \
    AuxControlsWidget.cpp \
    controlregisterpanel.cpp \
    delegates.cpp \
    DrumWidget.cpp \
    intdelegate.cpp \
    PanelWidget.cpp \
    PowerPultWidget.cpp \
    PultWIdget.cpp \
    ural_cpu.cpp \
    printdevice.cpp \
    qural.cpp \
    punchdrives.cpp

HEADERS  += \
    AuxControlsWidget.hpp \
    controlregisterpanel.hpp \
    delegates.hpp \
    DrumWidget.hpp \
    PanelWidget.hpp \
    PultWIdget.hpp \
    ural_cpu.hpp \
    PowerPultWidget.hpp \
    printdevice.hpp \
    qural.hpp \
    intdelegate.hpp \
    punchdrives.hpp

FORMS    += \
    AdderRegisterPanel.ui \
    ArithmUnitRegisterPanel.ui \
    AuxControlsWidget.ui \
    CommandDecoderWidget.ui \
    CommandRegisterPanel.ui \
    ControlRegisterPanel.ui \
    DebugPanel.ui \
    DrumWidget.ui \
    ModesPanel.ui \
    PanelWidget.ui \
    PCWIdget.ui \
    PowerPultWidget.ui \
    PultWIdget.ui \
    StatusRegisterPanel.ui \
    StopReasonsPanel.ui \
    printdevice.ui \
    punchtapewidget.ui

unix {
QMAKE_RPATHDIR += $$OUT_PWD/../libural
LIBS += \
    -L$$OUT_PWD/../libural -lural
}

win32 {
message("Win32...")
QMAKE_CXXFLAGS += -D__NO_INLINE__
LIBS += -Wl,-rpath=../libural/release/ -L../libural/release/ ../libural/release/ural.dll
}

HEADERS += console.hpp magnetic.hpp
panel_tests {
    QT += testlib
    TARGET = panel-tests
    SOURCES -= main.cpp
    SOURCES += ../tests/panel.cpp
}
