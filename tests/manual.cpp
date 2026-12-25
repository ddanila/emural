// Exercise the production CPU without Qt. Machine numbers are octal.
#include <iostream>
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

int failures, known, passed;
void check(string name, string expected, string actual, string discrepancy = "") {
    string status;
    if (expected == actual && discrepancy.empty()) {
        status = "PASS";
        ++passed;
    } else if (!discrepancy.empty() && actual == discrepancy && expected != actual) {
        status = "XFAIL";
        ++known;
    } else {
        status = expected == actual ? "XPASS" : "FAIL";
        ++failures;
    }
    cerr << status << " " << name << " expected [" << expected
         << "] observed [" << actual << "]\n";
}

const unsigned loader[] = {0310011,010003,01723,0,0315724,010004,07402};

struct Rig : URAL::IPrintDevice, URAL::IExtMemoryDevice {
    URAL::CPU c;
    string log, zones;
    unsigned zone = 0, pos = 0;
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
    void searchZone(uint8_t z) override {
        zones += octals(z);
        zone = z;
        pos = 0;
    }
    Word readWord() override { log += " unexpected-readWord"; return Word(); }
    bool readHalfWord(Half &h) override {

        h.data = zone == 2 ? loader[pos] : zone == 3 && !pos ? 0370000 : 0;
        ++pos;
        return false; // Ordinary data frame, no zone marker (QtPunchDrive).
    }
    void put(unsigned a, unsigned v) {
        if (a%2) c.drum[a/2].halfWords.least = v;
        else c.drum[a/2].halfWords.most = v;
    }
    void at(unsigned a, unsigned v) {
        c.setRegSCHK(a);
        c._RGK.data = v;
        c.start();
    }
    bool stopped() { return (c.statusRegister() & 0400) != 0; }
    string state() { return octals(c.regSCHK(),c._RGK.data,c.regDSHK(),stopped()); }
    string result() {
        return octals(c.S.value.sign(),c.S.value.magnitude(),c.omega(),c.phi());
    }
    void boot() {
        // Simulate only the initial transfer. CPU has no initial-start entry point.
        searchZone(2);
        Half h;
        for (unsigned a = 2; a <= 010; ++a) {
            readHalfWord(h);
            put(a,h.data);
        }
        at(2,c.drum[1].halfWords.most);
    }
};

int main() {
    ostringstream diagnostics;
    auto original = cout.rdbuf(diagnostics.rdbuf());
    // Separate static fixtures zero even the private scratch registers.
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
    entry.c._RGAU.data = input;
    entry.c.S.value = entry.c._RGAU.dPrec;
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
    check("T45 product","3 306717777755 1 0",mul.result(),"2 243777777632 0 1");
    divi.c.S.value.setMagnitude(91*(sign/256));
    divi.c.drum[0100].data = 7*(sign/16);
    divi.at(0,074200);
    unsigned ticks = 0;
    do { divi.c.tact(); ++ticks; } while (!divi.c.regSCHK() && ticks < 5);
    check("T51 quotient",octals(0,13*(sign/16),0,0),divi.result(),"0 317777777777 0 0");
    check("T46 division tacts","4",octals(ticks),"1");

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
    check("T37 negative overflow","2 77777777776 1 1",neg.result(),"2 77777777776 0 1");
    for (unsigned i=0; i<2; ++i) {
        Rig &r = immediate[i];
        r.at(0,i ? 0204001 : 0200001);
        r.c.tact();
        check("T69 constant "+octals(i),octals(i),octals(r.c.omega()),octals(1-i));
    }
    stopLoad.c.drum[03422/2].data = 0123;
    stopLoad.at(0131,0377422);
    stopLoad.c.tact();
    check("Z11 stop and load","1 123",octals(stopLoad.stopped(),stopLoad.c.S.value.magnitude()),"0 0");
    trace.put(01242,0200000);
    trace.at(0,0221242);
    trace.c.singleStep();
    trace.c.setPrintMode(URAL::PRINT_MODE2);
    trace.c.start();
    trace.c.tact();
    const string firstPair = " C1242 200000 W0";
    check("Z10 first pair",firstPair,trace.log.substr(0,firstPair.size())," W0 C1243 0");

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
        f.c.tact();
        check("Z7 phi "+octals(i), i&2 ? "304 220320 7 0" :
              i ? "305 27304 7 1" : "305 27304 7 0",f.state(),
              i&2 ? "" : i ? "304 220320 7 1" : "305 220320 7 0");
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
        p.c.setPrintMode(i ? URAL::PRINT_MODE2 : URAL::PRINT_MODE1);
        p.put(0562,027540);
        p.put(0563,047540);
        p.c.drum[03540/2].data = 0123;
        p.at(0,0220562);
        p.c.tact();
        p.c.tact();
        // Observe only the steady-state listing, starting with 0562.
        auto start = p.log.find(" C562");
        check("Z9-10 print "+octals(i),i ? " C562 27540 W123 C563 47540" :
              " C562 27540 C563 47540",start == string::npos ? p.log : p.log.substr(start));
        if (i) check("Z10 executes","123",octals(p.c.S.value.magnitude()));
    }

    static Rig listing, tape, fourth, halt;
    listing.put(0562,0220600);
    listing.put(0563,047540);
    listing.at(0,0220562);
    listing.c.singleStep();
    listing.c.setPrintMode(URAL::PRINT_MODE1);
    listing.c.start();
    listing.c.tact();
    check("Z8 sequential listing", " C562 220600 C563 47540",listing.log," C600 0");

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
    check("T43 half squared",octals(0,sign/4,0,0),square.result(),"0 0 0 0");

    tape.boot();
    tape.c.tact();
    tape.c.tact();
    check("Z19 selected", "23 4 1723 31 0",tape.zones+" "+tape.state(),"23 4 1723 1 0");
    tape.c.tact();
    check("Z18 first zone-3 half", "370000 7402",
          octals(tape.c.drum[4].halfWords.least,tape.c.drum[4].halfWords.most),"0 370000");
    for (int n=0; n<5 && !tape.stopped(); ++n) tape.c.tact();
    check("Z20 bounded replay zones/stop", "234 1",tape.zones+" "+octals(tape.stopped()),"234 0");
    fourth.at(6,0315724);
    fourth.put(7,010004);
    fourth.put(010,07402);
    for (int n=0;n<3;++n) fourth.c.tact();
    check("Z18 zone-4 dispatch", "4 11",fourth.zones+" "+octals(fourth.c.regSCHK()));
    halt.at(011,0370000);
    halt.c.tact();
    check("Z20 halt","1",octals(halt.stopped()),"0");
    cout.rdbuf(original);
    cerr << passed << " passed, " << known << " known discrepancies, "
         << failures << " unexpected\n";
    return failures != 0;
}
