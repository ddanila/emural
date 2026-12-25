// Exercise the production CPU without Qt. Machine numbers are octal.
#include <iostream>
#include <fstream>
#include <random>
#include <sstream>
#include <string>
#include "ural_cpu.hpp"

using namespace std;
using Word = URAL::Word_t;
using Half = URAL::HalfWord_t;
using Number = uint64_t;

template<class... Values> string octals(Values... v) {
    ostringstream out;
    out << oct;
    int unused[] = {0, ((void)(out << Number(v) << ' '), 0)...};
    (void)unused;
    string s = out.str();
    return s.substr(0, s.size()-1);
}

int failures, passed;
void check(string name, string expected, string actual) {
    const bool match = expected == actual;
    const char *status = match ? "PASS" : "FAIL";
    if (match) ++passed;
    else ++failures;
    cerr << status << " " << name << " expected [" << expected
         << "] observed [" << actual << "]\n";
}

struct Rig : URAL::IPrintDevice, URAL::PunchTape {
    URAL::CPU c;
    string log, zones;

    Rig() : c(*this,*this) {
        c.clearDrum();
        c.reset();
        c.setAddressBlock(0);
    }
    void printWord(Word w) override { log += " W" + octals(w.data); }
    void printCommand(uint16_t a, Half h) override {
        log += " C" + octals(a,h.data);
    }
    void printResult(Word w) override { log += " R" + octals(w.data); }
    void lineFeed() override { log += " LF"; }
    URAL::TapeError searchZone(unsigned z) override {
        zones += octals(z);
        return PunchTape::searchZone(z);
    }
    void mount() {
        ifstream input("tests/loader.upt");
        check("Z18 mount","0",octals(unsigned(load(input))));
    }
    void run(unsigned limit) {
        while (limit-- && c.tact()) {}
    }
    void put(unsigned a, unsigned v) {
        if (a%2) c.drum[a/2].halfWords.least = v;
        else c.drum[a/2].halfWords.most = v;
    }
    void at(unsigned a, unsigned v) {
        c.setRegSCHK(a);
        c.setCommand(v);
        c.start();
    }
    bool stopped() { return (c.statusRegister() & 0400) != 0; }
    string state() { return octals(c.regSCHK(),c._RGK.data,c.regDSHK(),stopped()); }
    string result() {
        return octals(c.S.value.sign(),c.S.value.magnitude(),c.omega(),c.phi());
    }
};

int main() {
    static Rig reset, step, address, entry, sub, diff, mul, divi, over;
    reset.at(0123,0222740);
    reset.put(0,1);
    reset.put(03777,2);
    reset.c.reset();
    check("Z5 reset", "0 0 0 1", reset.state());
    reset.c.clearDrum();
    Number bits = 0;
    for (auto &w : reset.c.drum) bits |= w.data;
    check("Z4 erase", "0", octals(bits));
    step.put(02740,0160101);
    step.at(0,0222740);
    step.c.singleStep();
    check("Z12 step", "2740 160101 22 1", step.state());
    address.put(1,0222740);
    address.c.setAddressBlock(04001);
    address.at(0,0170400);
    address.c.tact();
    check("Z6 address", "1 222740 17 1", address.state());

    const Number sign = 1ULL<<35;
    Number input = sign | (0x937689432ULL >> 1);
    check("Z13 packed", "623355045031", octals(input));
    Word keyboard;
    keyboard.data = input;
    entry.c.enter(keyboard);
    check("Z13 conversion", octals(3,(sign-1)^ (input-sign)),
          octals(entry.c.S.value.sign(),entry.c.S.value.magnitude()));
    entry.at(0,0164200);
    entry.c.tact();
    check("T68 store", octals(input), octals(entry.c.drum[0100].data));

    sub.c.S.value.setMagnitude(0252005520055ULL);
    sub.c.drum[0100].data = 0151001250152ULL;
    sub.at(0,034200);
    sub.c.tact();
    check("T39 subtract","0 101004247703 0 0",sub.result());
    diff.c.S.value.setSign(3);
    diff.c.S.value.setMagnitude((sign-1)^050507705050ULL);
    diff.c.drum[0100].data = 017170001010ULL;
    diff.at(0,044200);
    diff.c.tact();
    check("T40 magnitudes","0 31317704040 0 0",diff.result());
    mul.c._RGAU.data = sign | 0127000000032ULL;
    mul.c.drum[0100].data = 0250000000002ULL;
    mul.at(0,054200);
    mul.c.tact();
    check("T45 product","3 306717777755 1 0",mul.result());
    divi.c.S.value.setMagnitude(91*(sign/256));
    divi.c.drum[0100].data = 7*(sign/16);
    divi.at(0,074200);
    unsigned ticks = 0;
    do {
        divi.c.tact();
        ++ticks;
        if (ticks==1) check("T50 initial difference",octals(3,sign-1-21*(sign/256)),
                            octals(divi.c.S.value.sign(),divi.c.S.value.magnitude()));
        if (ticks==3) check("T50 remainder",octals(0,7*(sign/16)),
                            octals(divi.c.S.value.sign(),divi.c.S.value.magnitude()));
    } while (!divi.c.regSCHK() && ticks < 5);
    check("T51 quotient",octals(0,13*(sign/16),0,0),divi.result());
    check("T46 division tacts","4",octals(ticks));

    over.c.S.value.setMagnitude(sign/2);
    over.c.drum[0100].data = sign/2;
    over.at(0,014200);
    over.c.tact();
    check("T33 positive overflow","1 1",octals(over.c.S.value.sign(),over.c.phi()));

    static Rig neg, immediate[2], stopLoad, trace;
    neg.c.S.value.setSign(3);
    neg.c.S.value.setMagnitude(0057513053055ULL);
    neg.c.drum[0100].data = sign | 0357513053057ULL;
    neg.at(0,014200);
    neg.c.tact();
    check("T37 negative overflow","2 77777777776 1 1",neg.result());
    for (unsigned i=0; i<2; ++i) {
        Rig &r = immediate[i];
        r.at(0,i ? 0204001 : 0200001);
        r.c.tact();
        check("T69 constant "+octals(i),octals(i),octals(r.c.omega()));
    }
    stopLoad.c.drum[03422/2].data = 0123;
    stopLoad.at(0131,0377422);
    stopLoad.c.tact();
    check("Z11 stop and load","1 123",octals(stopLoad.stopped(),stopLoad.c.S.value.magnitude()));
    trace.put(01242,0200000);
    trace.at(0,0221242);
    trace.c.singleStep();
    trace.c.setPrintMode(URAL::PRINT_MODE2);
    trace.c.start();
    trace.c.tact();
    const string firstPair = " C1242 200000 W0";
    check("Z10 first pair",firstPair,trace.log.substr(0,firstPair.size()));

    static Rig flag[4], sw[2], branch[2], print[2];
    for (unsigned i=0; i<4; ++i) {
        Rig &f = flag[i];
        f.c.setPhiStop(i&1);
        f.c.setPhiBlock(i&2);
        f.c.S.value.setMagnitude(sign/2);
        f.c.drum[02242/2].data = sign/4;
        f.put(0304,0220320);
        f.put(0305,027304);
        f.at(0303,076242);
        for (int n=0; n<4; ++n) f.c.tact();
        check("Z7 phi "+octals(i), i&2 ? "304 220320 7 0" :
              i ? "305 27304 7 1" : "305 27304 7 0",f.state());
    }
    for (unsigned i=0; i<2; ++i) {
        Rig &s = sw[i];
        s.c.setControlSwitchRegister(i<<6);
        s.put(0130,0220214);
        s.put(0131,0377422);
        s.at(0127,0230006);
        s.c.tact();
        check("Z11 example "+octals(i),i ? "131 377422 23 0" : "130 220214 23 0",s.state());
        Rig &b = branch[i];
        b.c.drum[0100].data = (i ? sign : 0) | 1;
        b.put(1,0210606);
        b.at(0,024200);
        b.c.tact();
        b.c.tact();
        check("Z6 omega "+octals(i),octals(i,i ? 0606 : 2),octals(b.c.omega(),b.c.regSCHK()));
        Rig &p = print[i];
        p.put(0562,027540);
        p.put(0563,047540);
        p.c.drum[03540/2].data = 0123;
        p.at(0,0220562);
        p.c.singleStep(); // Position the counter before selecting either mode (Z8).
        p.c.setPrintMode(i ? URAL::PRINT_MODE2 : URAL::PRINT_MODE1);
        p.c.start();
        p.c.tact();
        if (i) check("Z10 executes","123",octals(p.c.S.value.magnitude()));
        p.c.tact();
        check("Z9-10 print "+octals(i),i ? " C562 27540 W123 C563 47540 W400000000000" :
              " C562 27540 C563 47540",p.log);
    }

    static Rig listing, tape, fourth, halt;
    listing.put(0562,0220600);
    listing.put(0563,047540);
    listing.at(0,0220562);
    listing.c.singleStep();
    listing.c.setPrintMode(URAL::PRINT_MODE1);
    listing.c.start();
    listing.c.tact();
    listing.c.tact();
    check("Z8 sequential listing", " C562 220600 C563 47540",listing.log);

    // Z13-15 correction via the high half, leaving the other half intact.
    static Rig patch;
    patch.put(0100,1);
    patch.put(0101,034206);
    patch.c._RGAU.data = Number(044206)<<18;
    patch.c.S.value = patch.c._RGAU.dPrec;
    patch.at(0,0160101);
    patch.c.singleStep();
    check("Z15 patch","1 44206",octals(patch.c.drum[040].halfWords.most,
                                        patch.c.drum[040].halfWords.least));
    static Rig square;
    square.c.S.value.setMagnitude(sign/2);
    square.c.drum[0100].data = sign/2;
    square.at(0,064200);
    square.c.tact();
    check("T43 half squared",octals(0,sign/4,0,0),square.result());

    tape.mount();
    ostringstream traceLog;
    tape.c.setTrace(&traceLog);
    tape.c.initialStart();
    tape.run(2);
    check("M106 boot search","1 2 31 0",tape.state());
    tape.run(8); // Seek and transfer seven halves.
    check("Smolnikov 103 boot branch", "1 220002 31 0",tape.state());
    tape.c.tact();
    check("Z18 boot", "2 310011 22 0",tape.state());
    tape.c.tact();
    tape.c.tact();
    check("Z19 seeking","4 10003 31 0",tape.state());
    tape.c.tact();
    check("Z19 selected", "23 4 1723 31 0",tape.zones+" "+tape.state());
    tape.c.tact();
    check("Z18 first zone-3 half", "370000 7402",
          octals(tape.c.drum[4].halfWords.least,tape.c.drum[4].halfWords.most));
    tape.run(2048);
    check("Z20 bounded replay zones/stop", "234 1",tape.zones+" "+octals(tape.stopped()));
    check("Z20 final state","12 0 37 1",tape.state());
    check("Z13 packed tape",octals(input,0x123456788ULL>>1,0),
          octals(tape.c.drum[01724/2].data,tape.c.drum[03402/2].data,tape.c.drum[03404/2].data));
    check("Z18 trace","1",octals(traceLog.str().find("write 11 ") != string::npos));
    fourth.mount();
    fourth.at(6,0315724);
    fourth.put(7,010004);
    fourth.put(010,07402);
    for (int n=0;n<600 && fourth.c.regSCHK()!=011;++n) fourth.c.tact();
    check("Z18 zone-4 dispatch", "4 11",fourth.zones+" "+octals(fourth.c.regSCHK()));
    halt.at(011,0370000);
    halt.c.tact();
    check("Z20 halt","1",octals(halt.stopped()));
    // Independent integer reference. Compare normal arithmetic, both
    // overflow directions and all combinations of operand signs.
    mt19937_64 random(1957);
    Rig math;
    unsigned mismatches = 0;
    for (unsigned n=0; n<2048; ++n) {
        const int64_t x = 1 + random()%(sign-1);
        const int64_t y = 1 + random()%(sign-1);
        const int64_t a = n&1 ? -x : x;
        const int64_t b = n&2 ? -y : y;
        for (unsigned op : {01,03,05,06,07}) {
            if (op == 07 && x >= y) continue;
            math.c.reset();
            math.c.enter(Word(a));
            math.c.drum[0100] = Word(b);
            if (op == 05) math.c.S.value = 1234;
            math.at(0,(op<<12)|04200);
            for (int j=0; j<(op == 07 ? 4 : 1); ++j) math.c.tact();
            int64_t expected = 0;
            if (op == 01) expected = a+b;
            if (op == 03) expected = a-b;
            if (op == 05 || op == 06) {
                const auto product = __int128(a)*b + (op == 05 ? 1234*__int128(sign) : 0);
                expected = (product + (product < 0 ? -int64_t(sign/2) : int64_t(sign/2))) / int64_t(sign);
            }
            if (op == 07) {
                expected = (__int128(x)*sign + y/2)/y;
                if ((a<0) != (b<0)) expected = -expected;
            }
            const auto actual = math.c.snapshot();
            const auto raw = expected < 0 ? (~Number(-expected) & (4*sign-1)) : Number(expected);
            if (actual.accumulator != raw || math.c.omega() != (expected<0) ||
                math.c.phi() != (std::abs(expected) >= int64_t(sign))) ++mismatches;
        }
    }
    check("random arithmetic mismatches","0",octals(mismatches));

    using Phase = URAL::CPU::Phase;
    using Stop = URAL::CPU::Stop;
    using Error = URAL::TapeError;
    Rig edge;
    edge.at(03777,0);
    edge.c.tact();
    check("counter wrap","0",octals(edge.c.regSCHK()));
    edge.c.drum[0100].data = sign;
    edge.at(0,0174200);
    edge.c.tact();
    check("T69 minus zero","1",octals(edge.c.omega()));
    edge.c.drum[0100].data = 0;
    edge.at(0,0174200);
    edge.c.tact();
    check("T69 plus zero","1",octals(edge.c.omega()));
    for (auto v : {Number(0),Number(1),sign/2}) {
        edge.c.reset();
        edge.c.S.value.setMagnitude(v == 1 ? sign-1 : sign/2);
        edge.c.drum[0100].data = v;
        edge.at(0,074200);
        edge.run(3);
        check("T145 hold","0 74200 7 0",edge.state());
        edge.c.tact();
        check("T149 excess","1 2",octals(edge.c.phi(),edge.c.regSCHK()));
        edge.c.tact();
        check("Z8 latched indication","1 3",octals(edge.c.phi(),edge.c.regSCHK()));
        edge.c.clearPhi();
        check("Z8 clear indication","0 3",octals(edge.c.phi(),edge.c.regSCHK()));
    }
    edge.at(1,074200);
    edge.c.singleStep();
    edge.c.reset();
    check("reset division","1",octals(edge.c.snapshot().phase==Phase::Ready));
    edge.at(0,0310000);
    edge.c.singleStep();
    check("Z6 no group step","1",octals(edge.c.snapshot().reason==Stop::GroupStep));
    edge.c.initialStart();
    edge.run(5);
    check("no medium","1",octals(edge.c.snapshot().tapeError==Error::Unavailable));
    istringstream invalid("8000x000000\n");
    check("malformed frame","1",octals(edge.load(invalid)==Error::Malformed));
    istringstream data("82000200000\n80000000000\n80000500000\n80000000000\n80000000000\n80000001000\n80000002000\n");
    edge.load(data);
    edge.c.initialStart();
    edge.run(5);
    check("missing zone","1",octals(edge.c.snapshot().tapeError==Error::MissingZone));
    edge.c.reset();
    edge.at(4,0313777);
    edge.put(5,010005);
    edge.put(6,0);
    edge.c.setTapeStop(true);
    edge.run(3);
    check("Z5 interlock","1",octals(edge.c.snapshot().tapeError==Error::Interlock));
    edge.c.setTapeStop(false);
    edge.c.start();
    edge.run(3);
    check("group wraps","1 2 7",octals(edge.c.drum[01777].halfWords.least,
                                       edge.c.drum[0].halfWords.most,edge.c.regSCHK()));
    edge.at(4,0310000);
    edge.put(6,2);
    edge.run(8);
    check("short zone","1",octals(edge.c.snapshot().tapeError==Error::ShortZone));
    edge.c.reset();
    edge.at(4,0314000);
    edge.put(6,1);
    edge.run(4);
    check("odd full end","1",octals(edge.c.snapshot().tapeError==Error::OddEnd));
    Rig mag;
    URAL::MagneticTape medium;
    mag.put(5,021173);
    mag.put(6,0);
    mag.at(4,0313777);
    mag.run(3);
    check("unmounted magnetic", "1", octals(mag.c.snapshot().tapeError==Error::Unavailable));
    istringstream zones("zone 0173\n123456\nzone 1173\n654321000007\n");
    check("M142 heads", "1", octals(medium.load(zones)==Error::None));
    for (string text : {"", "zone 0001\n", "000001\n", "zone 0200\n000000\n",
                        "zone 0001\nzone 0002\n000000\n", "zone 0001\n000008\n",
                        "zone 0001\n12345\n", "zone 0001\n123456\nzone 0001\n123456\n"}) {
        istringstream malformed(text);
        check("reject malformed magnetic", "1", octals(medium.load(malformed)==Error::Malformed));
    }
    mag.c.setMagnetic(&medium);
    mag.c.setTapeStop(true);
    mag.c.start();
    mag.run(3);
    check("lower head wraps, punched interlock independent","654321 7 7",
          octals(mag.c.drum[01777].halfWords.least,mag.c.drum[0].halfWords.most,mag.c.regSCHK()));
    mag.put(5,020173);
    mag.at(4,0314000);
    mag.run(4);
    check("short full read is atomic","1 7",octals(mag.c.snapshot().tapeError==Error::ShortZone,
          mag.c.drum[0].halfWords.most));
    mag.c.reset();
    mag.at(4,0310000);
    mag.c.setWriteProtect(true);
    mag.run(4);
    check("magnetic protected","1 7",octals(mag.c.snapshot().reason==Stop::WriteProtected,
          mag.c.drum[0].halfWords.most));
    mag.c.setWriteProtect(false);
    mag.c.start();
    mag.run(1);
    check("upper head resumed","123456",octals(mag.c.drum[0].halfWords.most));
    mag.put(5,021172);
    mag.at(4,0310000);
    mag.run(3);
    check("missing magnetic zone","1",octals(mag.c.snapshot().tapeError==Error::MissingZone));
    mag.c.reset();
    mag.put(5,030173);
    mag.at(4,0310000);
    mag.run(3);
    check("read-only mount","1",octals(mag.c.snapshot().tapeError==Error::ReadOnly));
    medium.setWritable(true);
    mag.c.setMagneticStop(true);
    mag.c.start();
    mag.run(1);
    check("Z5 magnetic interlock","1",octals(mag.c.snapshot().tapeError==Error::Interlock));
    mag.c.setMagneticStop(false);
    mag.put(6,1);
    mag.c.start();
    mag.run(1);
    check("M142 adjusted endpoint","5 1 2",octals(mag.c.snapshot().command,
          mag.c.snapshot().recording,mag.c.snapshot().total));
    mag.run(1);
    mag.c.setMagneticInhibit(true);
    mag.run(1);
    check("Z5 recording inhibited","1 1 0 0",octals(mag.c.snapshot().tapeError==Error::ReadOnly,
          mag.c.snapshot().transferred, medium.modified(),mag.c.setMagnetic(nullptr)));
    mag.c.reset();
    ostringstream retained;
    medium.save(retained);
    check("reset discards pending recording","1",octals(retained.str()=="zone 0173\n123456\nzone 1173\n654321000007\n"));
    mag.c.setWriteProtect(true);
    mag.c.setMagneticInhibit(false);
    mag.at(4,0310000);
    mag.run(5);
    check("drum inhibit independent of recording","1 7",octals(medium.modified(),mag.c.regSCHK()));
    mag.c.reset();
    mag.put(6,04000);
    mag.at(4,0314004);
    mag.run(3);
    check("M142 overlong","1",octals(mag.c.snapshot().tapeError==Error::TooLong));
    mag.c.reset();
    mag.at(4,0314006);
    mag.run(3);
    check("M142 maximum wrapped full span","4004 1776",octals(mag.c.snapshot().command,mag.c.snapshot().total));
    mag.run(01776);
    check("M142 maximum commit","7 0",octals(mag.c.regSCHK(),mag.c.snapshot().recording));
    Rig phase;
    phase.c.S.value.setMagnitude(1);
    phase.c.drum[0100].data = 7;
    phase.at(0,074200);
    phase.run(2);
    // 2^17 = 18724 * 7 + 4. Last digit 0 leaves 4 - 7 = -3 unrestored.
    check("T147 17 fraction bits","3 377777777774 0 0",phase.result());
    Rig loop;
    loop.put(1,0426430);
    loop.at(0,0252364);
    loop.c.tact();
    check("M131 index", "426430 424044 426430",
          octals(loop.c.snapshot().original,loop.c._RGK.data,loop.c.drum[0].halfWords.least));
    loop.put(1,0420001);
    loop.at(0,0250011);
    loop.c.tact();
    check("M134 opcode borrow","417770",octals(loop.c._RGK.data));
    loop.put(1,0240001);
    loop.at(0,0254001);
    loop.run(4097);
    check("M134 unreachable zero", "1 3776",octals(loop.c.regSCHK(),loop.c.snapshot().counter));
    loop.c.reset();
    loop.put(010,0502360);
    loop.put(1,0544130);
    loop.at(0,0300010);
    loop.c.tact();
    check("M129 modify","441550",octals(loop.c._RGK.data));
    loop.put(1,0607777);
    loop.put(2,0160010);
    loop.put(3,0250000);
    loop.put(4,0300010);
    loop.put(5,0257777);
    loop.at(0,0255642);
    loop.c.tact();
    check("M136 save","606135",octals(loop.c._RGK.data));
    loop.run(4);
    check("M137 restore instruction","255642",octals(loop.c._RGK.data));
    loop.c.tact();
    check("M137 counter","2135",octals(loop.c.snapshot().counter));
    loop.c.reset();
    check("reset counter","0",octals(loop.c.snapshot().counter));
    loop.put(010,1);
    loop.put(1,0300007);
    loop.put(2,0200000);
    loop.at(0,0300010);
    loop.run(2);
    check("M120 chained modifiers","200001",octals(loop.c._RGK.data));
    Rig logic;
    logic.c.drum[040].data=0400000000000ULL;
    logic.put(1,0134100);
    logic.put(2,0124100);
    logic.put(3,0144100);
    logic.at(0,0104100);
    for (unsigned op : {010,013,012,014}) {
        logic.run(1);
        check("signed zero " + octals(op),octals(op==014 ? 0 : (1ULL<<37)-1,op==010),
              octals(logic.c.snapshot().accumulator,logic.c.omega()));
    }
    logic.at(0,0144100);
    logic.run(1);
    check("T60 mismatch","1",octals(logic.c.omega()));
    logic.at(0,0154102);
    logic.run(2);
    check("T65 negative zero","400000000000 400000000000 1",
          octals(logic.c.drum[041].data,logic.c.snapshot().reg,logic.c.omega()));

    for (bool signedZero : {false,true}) {
        Rig shift;
        shift.c.setShiftSignedZero(signedZero);
        shift.c.drum[040].data = 1ULL << 34;
        shift.at(0,0200001);
        shift.put(1,0174100);
        shift.put(2,0110000);
        shift.run(3);
        check(signedZero ? "M256 shift -0" : "legacy shift -0",
              octals(1ULL<<35,signedZero),octals(shift.c.snapshot().reg,shift.c.omega()));
    }
    Rig norm;
    norm.c.S.value.setMagnitude(1);
    norm.at(0,0154100);
    norm.run(1);
    check("T65 first tact",octals(0,1ULL<<34,0),octals(norm.c.regSCHK(),
          norm.c.snapshot().accumulator,norm.c.drum[040].data));
    norm.c.setWriteProtect(true);
    norm.run(1);
    check("protected fraction","1 0",octals(norm.c.snapshot().reason==URAL::CPU::Stop::WriteProtected,
          norm.c.drum[040].data));
    norm.c.setWriteProtect(false);
    norm.c.start();
    norm.run(1);
    check("K28 fraction and exponent","200000000000 400042000000 0 1",
          octals(norm.c.drum[040].data,norm.c.snapshot().reg,norm.c.omega(),norm.c.regSCHK()));
    norm.at(0,0204107);
    norm.put(1,0174104);
    norm.c.drum[042].data = 0400042000000ULL;
    norm.put(2,0110000);
    norm.run(3);
    check("M125 right seven",octals(0400042000000ULL>>7),octals(norm.c.snapshot().reg));
    norm.c.reset();
    norm.c.drum[040].data=0377777777777ULL;
    norm.put(1,0264100);
    norm.put(2,0154102);
    norm.at(0,0024100);
    norm.run(2);
    check("T70 checksum inhibits overflow","2 0 1",octals(norm.c.regSCHK(),norm.c.phi(),norm.c.S.value.sign()));
    norm.run(2);
    check("normalize excess","377777777777 1000000",octals(norm.c.drum[041].data,norm.c.snapshot().reg));
    Rig wide;
    wide.c.drum[040].data = sign/2;
    wide.put(0,0264100);
    wide.put(1,0164102);
    wide.c.setRepeat(true);
    wide.at(0,0264100);
    wide.run(8); // 4 units wrap into the lowest extra position.
    check("T35 carry enters guard","0 0",octals(wide.c.snapshot().accumulator,wide.c.phi()));
    wide.run(8*63);
    check("T35 carry leaves guard","1",octals(wide.c.snapshot().accumulator));
    wide.c.reset();
    wide.c.setRepeat(false);
    wide.c.enter(Word(sign/2));
    wide.at(0,0264100);
    wide.run(2);
    check("T168 store 01","400000000000",octals(wide.c.drum[041].data));
    wide.c.enter(Word(-int64_t(sign/2)));
    wide.c.drum[040].data = sign | (sign/2);
    wide.at(0,0264100);
    wide.run(2);
    check("T168 store 10","0",octals(wide.c.drum[041].data));
    cerr << passed << " passed, " << failures << " unexpected\n";
    return failures != 0;
}
