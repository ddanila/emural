#-------------------------------------------------
#
# Project created by QtCreator 2015-11-11T10:35:30
#
#-------------------------------------------------

QT       += core gui
CONFIG += c++17

greaterThan(QT_MAJOR_VERSION, 4): QT += widgets

TARGET = keydev
TEMPLATE = app

INCLUDEPATH += ../libural

SOURCES += main.cpp\
        mainwindow.cpp \
    controlreaddevice.cpp

HEADERS  += mainwindow.hpp \
    controlreaddevice.hpp

FORMS    += mainwindow.ui \
    controlreaddevice.ui \
    outputpuncher.ui

unix {
QMAKE_RPATHDIR += $$OUT_PWD/../libural
LIBS += \
    -L$$OUT_PWD/../libural -lural
}

win32 {
QMAKE_CXXFLAGS += -D__NO_INLINE__
LIBS += -Wl,-rpath=../libural/release/ -L../libural/release/ ../libural/release/ural.dll
}
