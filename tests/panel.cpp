// Drive the same widgets and timer connections as the interactive binary.
#include <QApplication>
#include <QTest>
#include <QTemporaryDir>
#include <QTextEdit>
#include <fstream>
#include <iostream>
#include "console.hpp"

#define REQUIRE(condition) do { if (!(condition)) { \
    std::cerr << "Panel failure, line " << __LINE__ << " " #condition << '\n'; \
    return 1; } } while (false)

static void click(QWidget &panel, const QString &name)
{
    auto button = panel.findChild<QAbstractButton*>(name);
    if (!button) qFatal("Missing control %s", qPrintable(name));
    QTest::mouseClick(button, Qt::LeftButton);
}

static void enter(QWidget &panel, QString prefix, QString octal)
{
    for (int i=0; i<octal.size(); ++i)
        click(panel, prefix + QString::number(octal.size()-i) + "_" + octal[i] + "button");
}

int main(int argc, char **argv)
{
    QApplication app(argc, argv);
    Console m;
    m.show();
    QTest::qWait(50);
    using Stop = URAL::CPU::Stop;
    auto &c = m.cpu;
    auto &p = m.panel;
    auto &aux = m.controls;
    enter(p, "addr", "222740");
    click(p,"commandSetButton");
    REQUIRE(c._RGK.data == 0222740);
    c.drum[02740/2].halfWords.most = 0160101;
    click(p,"singleStepButton");
    REQUIRE(c.regSCHK() == 02740 && c._RGK.data == 0160101);
    click(p,"commandResetButton");
    click(p,"commandSetButton");
    REQUIRE(c._RGK.data == 0);
    enter(p, "reg", "223355045031");
    click(p,"commandResetButton_4");
    click(p,"adderSetButton");
    REQUIRE(c._RGAU.data == 0623355045031ULL && c.S.value.sign() == 3);
    auto text = m.printer.findChild<QTextEdit*>("textArea");
    REQUIRE(text);
    click(aux,"prinAdderBtn");
    REQUIRE(QTest::qWaitFor([&]{return !m.printer.busy();}, 2500));
    REQUIRE(text->toPlainText().contains("-937689432"));
    click(p,"commandResetButton_3");
    click(p,"adderSetButton");
    REQUIRE(c.S.value.sign()==0);
    click(p,"adderResetButton");
    click(p,"adderSetButton");
    REQUIRE(!c.snapshot().accumulator && !c._RGAU.data);
    click(p,"resetButton");
    c.drum[0].halfWords.least = 0220011;
    click(aux,"ab1");
    click(aux,"abUse");
    click(p,"startButton");
    REQUIRE(QTest::qWaitFor([&]{return c.snapshot().reason == Stop::Address;},1500));
    REQUIRE(c.regSCHK()==1 && c._RGK.data==0220011);
    click(aux,"abUse");
    click(p,"pushButton_8");
    click(p,"singleStepButton");
    REQUIRE(c.regSCHK()==2);
    click(p,"checkBox_19");
    click(p,"singleStepButton");
    REQUIRE(c.regSCHK()==2);
    click(p,"checkBox_19");

    c._RGK.data = 014200;
    c.S.value.setMagnitude(1ULL<<34);
    c.drum[0100].data = 1ULL<<34;
    click(aux,"stopOnPhiBtn");
    click(p,"singleStepButton");
    REQUIRE(c.phi() && c.snapshot().reason==Stop::Overflow);
    click(aux,"pushButton_4");
    REQUIRE(!c.phi());
    click(aux,"stopOnPhiBtn");

    click(p,"resetButton");
    c._RGK.data = 027540;
    click(aux,"printMode1");
    click(p,"singleStepButton");
    REQUIRE(QTest::qWaitFor([&]{return !m.printer.busy();},2500));
    REQUIRE(text->toPlainText().contains("02 7540"));
    click(aux,"printMode1");
    click(p,"resetButton");
    c.setRegSCHK(01242);
    c._RGK.data = 0200000;
    click(aux,"printMode2");
    click(p,"singleStepButton");
    REQUIRE(QTest::qWaitFor([&]{return !m.printer.busy();},3000));
    REQUIRE(text->toPlainText().contains("1242     200000000000"));
    REQUIRE(text->toPlainText().endsWith("000000000000"));
    click(aux,"printMode2");
    QTest::keyPress(&p,Qt::Key_F6);
    QTest::keyPress(&p,Qt::Key_F7);
    REQUIRE(c.drum[0].data);
    REQUIRE(QTest::qWaitFor([&]{return !c.drum[0].data;},1800));
    QTest::keyRelease(&p,Qt::Key_F7);
    QTest::keyRelease(&p,Qt::Key_F6);

    click(p,"pushButton_4");
    REQUIRE(QTest::qWaitFor([&]{return c.snapshot().reason==Stop::Tape;},1000));
    REQUIRE(c.snapshot().tapeError==URAL::TapeError::Unavailable);
    std::ifstream input("tests/loader.upt");
    REQUIRE(m.drive.tape().load(input)==URAL::TapeError::None);
    m.drive.refresh();
    click(p,"checkBox_4");
    click(p,"pushButton_4");
    REQUIRE(QTest::qWaitFor([&]{return c.snapshot().tapeError==URAL::TapeError::Interlock;},1000));
    click(p,"checkBox_4");
    REQUIRE(QTest::qWaitFor([&]{return c.snapshot().reason==Stop::Halt;},30000));
    REQUIRE(c.regSCHK()==012 && c.regDSHK()==037);
    REQUIRE(c.drum[01724/2].data==0623355045031ULL);
    enter(p, "addr", "025724");
    click(p,"commandSetButton");
    click(p,"singleStepButton");
    REQUIRE(c._RGAU.data == 0623355045031ULL && c.S.value.sign() == 3);
    text->clear();
    click(aux,"prinAdderBtn");
    REQUIRE(QTest::qWaitFor([&]{return !m.printer.busy();},2500));
    REQUIRE(text->toPlainText().contains("-937689432"));
    REQUIRE(argc==9);
    std::ifstream program(argv[1]);
    m.load(ural_image::Image(program));
    REQUIRE(c.regSCHK()==020 && !c.drum[01724/2].data);
    auto view = m.drum.findChild<QTableWidget*>("drumView");
    REQUIRE(view && view->item(0,3)->text()=="-Сл2 0111");
    click(p,"singleStepButton");
    REQUIRE(c.snapshot().original==0420111 && c.snapshot().command==0420100);
    REQUIRE(m.drum.findChild<QLabel*>("commandPreview")->text().contains("420111 → 420100"));
    QTemporaryDir folder;
    REQUIRE(folder.isValid());
    auto path = folder.filePath("test.umt");
    auto &drive = m.magnetic;
    click(p,"resetButton");
    click(drive,"blankTape");
    REQUIRE(m.medium.canWrite());
    c.drum[010].data = 0314100031173ULL;
    c.drum[011].data = 0004100370000ULL;
    c.drum[040].data = 0123456654321ULL;
    c.position(020);
    click(p,"checkBox_2");
    click(p,"checkBox_3");
    click(p,"startButton");
    REQUIRE(QTest::qWaitFor([&]{return c.snapshot().tapeError==URAL::TapeError::Interlock;},1000));
    REQUIRE(c.snapshot().direction==URAL::CPU::Direction::Record && c.snapshot().head==1);
    REQUIRE(drive.findChild<QLabel*>("magneticStatus")->text().contains("1173"));
    click(p,"checkBox_2");
    REQUIRE(QTest::qWaitFor([&]{return c.snapshot().tapeError==URAL::TapeError::ReadOnly;},1000));
    REQUIRE(!m.medium.modified());
    click(p,"checkBox_3");
    click(p,"startButton");
    REQUIRE(QTest::qWaitFor([&]{return c.snapshot().reason==Stop::Halt;},1000));
    REQUIRE(m.medium.modified() && !drive.saveFile(folder.path()) && m.medium.modified());
    REQUIRE(drive.saveFile(path) && !m.medium.modified());
    click(drive,"ejectTape");
    REQUIRE(drive.mount(path) && !m.medium.canWrite());
    auto protection = drive.findChild<QCheckBox*>("mediaProtect");
    REQUIRE(protection->isChecked());
    protection->click();
    REQUIRE(m.medium.canWrite());
    protection->click();
    REQUIRE(!m.medium.canWrite());
    c.drum[010].halfWords.least = 021173;
    c.drum[040].data = 0;
    c.position(020);
    click(p,"startButton");
    REQUIRE(QTest::qWaitFor([&]{return c.snapshot().reason==Stop::Halt;},1000));
    REQUIRE(c.drum[040].data==0123456654321ULL);
    REQUIRE(drive.unload());
    // Use this same console and drives at full speed for the long M262 job.
    c.clearDrum();
    REQUIRE(drive.mount("library/media/runnable.umt"));
    std::ifstream deck("library/media/loader.upt");
    REQUIRE(m.drive.tape().load(deck)==URAL::TapeError::None);
    c.initialStart();
    for (unsigned next : {06u,03721u,03732u}) {
        c.start();
        for (int i=0; i<15000 && c.tact(); ++i) {}
        REQUIRE(c.snapshot().reason==Stop::Halt && c.snapshot().pc==next);
        if (next==03721) REQUIRE(c.snapshot().reg==0);
    }
    REQUIRE(c.snapshot().reg==0523767333650ULL);
    std::cout << "Qt magnetic interlock, recording and playback passed\n";
    REQUIRE(drive.unload());
    click(drive,"blankTape");
    for (int i=2; i<=3; ++i) {
        c.clearDrum();
        std::ifstream era(argv[i]);
        REQUIRE(m.drive.tape().load(era)==URAL::TapeError::None);
        c.initialStart();
        for (int t=0; t<20000 && c.tact(); ++t) {}
        REQUIRE(c.snapshot().reason==Stop::Halt);
        if (i==2) {
            REQUIRE(c.snapshot().pc==01403 && m.medium.modified());
            auto recording = folder.filePath("era.umt");
            REQUIRE(drive.saveFile(recording) && drive.unload() && drive.mount(recording));
        }
    }
    REQUIRE(c.drum[0100/2].halfWords.most==012);
    std::cout << "Qt Эра translation and magnetic reload passed\n";
    REQUIRE(drive.unload() && drive.mount(QString::fromLocal8Bit(argv[4])));
    c.clearDrum();
    std::ifstream sigma(argv[5]);
    REQUIRE(m.drive.tape().load(sigma)==URAL::TapeError::None);
    c.initialStart();
    for (int t=0; t<1000000 && c.tact(); ++t) {}
    REQUIRE(c.snapshot().reason==Stop::Halt && !c.phi());
    REQUIRE(c.drum[060/2].data==0202000000007ULL); // s(1,1) = 65
    std::cout << "Qt Chapter VII Sigma replay passed\n";
    REQUIRE(drive.unload() && drive.mount(QString::fromLocal8Bit(argv[6])));
    c.clearDrum();
    std::ifstream square(argv[7]);
    REQUIRE(m.drive.tape().load(square)==URAL::TapeError::None);
    c.initialStart();
    for (int t=0; t<100000 && c.tact(); ++t) {}
    REQUIRE(c.snapshot().reason==Stop::Halt && !c.phi());
    REQUIRE(c.drum[0203/2].halfWords.least==1);
    REQUIRE(c.drum[0204/2].halfWords.most==5);
    std::cout << "Qt Chapter VII square overlay replay passed\n";
    for (const char *id : {"E15", "E14", "E30"}) {
        const std::string dir = std::string(argv[8]) + "/" + id;
        REQUIRE(drive.unload() && drive.mount(QString::fromStdString(dir + "/native.umt")));
        c.clearDrum();
        std::ifstream deck(dir + "/reload.upt");
        REQUIRE(m.drive.tape().load(deck)==URAL::TapeError::None);
        c.initialStart();
        for (int t=0; t<2000000 && c.tact(); ++t) {}
        REQUIRE(c.snapshot().reason==Stop::Halt && !c.phi());
        REQUIRE(c.drum[0203/2].halfWords.least==1);
        std::cout << "Qt exercise " << id << " passed\n";
    }
    std::cout << "Panel, printer and timed loader passed\n";
}
