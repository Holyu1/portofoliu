#include <iostream>
#include <fstream>
#include <string>
using namespace std;
class DispozitivMasurareInterfata {
public:
    virtual float nivelMediuPoluare() = 0;
    virtual ~DispozitivMasurareInterfata() {}
};
class SenzorPoluare: public DispozitivMasurareInterfata {
private:
    string adresa;
    long timpDeFunctionare;
    int nrInregistrari;
    int* valori;
    const int idSenzor = 1;
    static string producator;
public:
    void serializare() {
        ofstream f("examen.bin",ios::binary);
        if (f.is_open()) {
            f.write((char*)&nrInregistrari,sizeof(nrInregistrari));
            if (nrInregistrari > 0) {
                for (int i = 0 ;i <nrInregistrari;i++)
                    f.write((char*)&valori[i], sizeof(valori[i]));
            }
            f.close();
        }else
            cout << "nu s-a deschis fisierul";
    }
    void deserializare() {
        ifstream f("examen.bin",ios::binary);
        if (f.is_open()) {
            f.read((char*)&nrInregistrari,sizeof(nrInregistrari));
            delete[] valori;
            if (nrInregistrari <= 0) {
                nrInregistrari = 0;
                valori = nullptr;
            }else {
                valori = new int[nrInregistrari];
                for (int i = 0;i<nrInregistrari;i++)
                    f.read((char*)&valori[i],sizeof(valori[i]));
            }
        }else
            cout <<"nu";
        f.close();
    }
    SenzorPoluare():idSenzor(0) {
        adresa = "N/A";
        timpDeFunctionare = 0;
        nrInregistrari = 0;
        valori = nullptr;
    }
    SenzorPoluare(int idSenzor, int nrInregistrari, int* valori): idSenzor(idSenzor) {
        adresa = "N/A";
        int ok = 1;
        timpDeFunctionare = 0;
        if (valori != nullptr && nrInregistrari > 0)
            for (int i = 0;i<nrInregistrari;i++)
                if (valori[i] < 1 || valori[i] > 100)
                    ok = 0;
        if (valori == nullptr || nrInregistrari <= 0 || ok == 0) {
            this->valori = nullptr;
            this->nrInregistrari = 0;
        }else {
            this->nrInregistrari = nrInregistrari;
            this->valori = new int[this->nrInregistrari];
            for (int i = 0;i<nrInregistrari;i++)
                this->valori[i] = valori[i];
        }
    }
    SenzorPoluare(const SenzorPoluare& S): idSenzor(S.idSenzor) {
        adresa = S.adresa;
        int ok = 1;
        timpDeFunctionare = S.timpDeFunctionare;
        if (S.valori != nullptr && S.nrInregistrari > 0)
            for (int i = 0;i<S.nrInregistrari;i++)
                if (S.valori[i] < 1 || S.valori[i] > 100)
                    ok = 0;
        if (S.valori == nullptr || S.nrInregistrari <= 0 || ok == 0) {
            this->valori = nullptr;
            this->nrInregistrari = 0;
        }else {
            this->nrInregistrari = S.nrInregistrari;
            this->valori = new int[this->nrInregistrari];
            for (int i = 0;i<nrInregistrari;i++)
                this->valori[i] = S.valori[i];
        }
    }
    int getNrInregistrari() const{
        return nrInregistrari;
    }
    int* getValori() {
        if (nrInregistrari < 0 || valori == nullptr)
            return nullptr;
        int* copie = new int[nrInregistrari];
        for (int i = 0;i<nrInregistrari;i++)
            copie[i] = valori[i];
        return copie;
    }
    void setValori(int* nouv, int nou_nr_ing) {
        if (nouv != nullptr && nou_nr_ing > 0) {
            int ok = 1;
            for (int i = 0;i<nou_nr_ing;i++)
                if (nouv[i] < 1 || nouv[i] > 100) {
                    ok = 0;
                    i = nou_nr_ing;
                }
            if (ok==0)
                for (int i = 0 ;i<nou_nr_ing;i++)
                    valori[i] = 0;
            else {
                nrInregistrari = nou_nr_ing;
                delete[] valori;
                valori = new int[nou_nr_ing];
                for (int i = 0;i <nrInregistrari;i++)
                    valori[i] = nouv[i];
            }
        }
    }
    ~SenzorPoluare() {
        delete[] valori;
        valori = nullptr;
    }
    SenzorPoluare& operator= (const SenzorPoluare& S) {
        if (this!=&S) {
            adresa = S.adresa;
            int ok = 1;
            timpDeFunctionare = S.timpDeFunctionare;
            if (S.valori != nullptr && S.nrInregistrari > 0)
                for (int i = 0;i<S.nrInregistrari;i++)
                    if (S.valori[i] < 1 || S.valori[i] > 100)
                        ok = 0;
            delete[] valori;
            if (S.valori == nullptr || S.nrInregistrari <= 0 || ok == 0) {
                this->valori = nullptr;
                this->nrInregistrari = 0;
            }else {
                this->nrInregistrari = S.nrInregistrari;
                this->valori = new int[this->nrInregistrari];
                for (int i = 0;i<nrInregistrari;i++)
                    this->valori[i] = S.valori[i];
            }
        }
        return *this;
    }
    int operator()(int index) {
        if (valori == nullptr || nrInregistrari < 0 || index < 0 || index > nrInregistrari - 1)
            return -1;
        else
            return valori[index];
    }
    float nivelMediuPoluare() override {
        int suma = 0;
        for (int i = 0;i<nrInregistrari;i++)
            suma = suma + valori[i];
        return nrInregistrari != 0?(float) suma/nrInregistrari : 0;
    }
    bool operator<= (const SenzorPoluare& S) const {
        if (adresa != S.adresa)
            throw -1;
        return nrInregistrari <= S.nrInregistrari;
    }
    void setAdresa(string adresan) {
        adresa = adresan;
    }
};
class Localitate
{
private:
    string denumire;
    SenzorPoluare* s = nullptr;
    int nrSenzori = 0;
public:
    Localitate() {

    }
    Localitate(string denumire, SenzorPoluare* s, int nrSenzori) {
        this->denumire = denumire;
        if (s != nullptr && nrSenzori > 0) {
            this->nrSenzori = nrSenzori;
            this->s = new SenzorPoluare[nrSenzori];
            for (int i = 0;i<this->nrSenzori;i++)
                this->s[i] = s[i];
        }else {
            this->s = nullptr;
            nrSenzori = 0;
        }
    }
    Localitate(const Localitate& L) {
        denumire = L.denumire;
        delete[] s;
        if (L.s == nullptr || L.nrSenzori <= 0) {
            s = nullptr;
            nrSenzori = 0;
        }else {
            nrSenzori = L.nrSenzori;
            s = new SenzorPoluare[nrSenzori];
            for (int i = 0;i<nrSenzori;i++)
                s[i] = L.s[i];
        }
    }
    Localitate& operator= (const Localitate& L) {
        if (this!=&L) {
            denumire = L.denumire;
            delete[] s;
            if (L.s == nullptr || L.nrSenzori <= 0) {
                s = nullptr;
                nrSenzori = 0;
            }else {
                nrSenzori = L.nrSenzori;
                s = new SenzorPoluare[nrSenzori];
                for (int i = 0;i<nrSenzori;i++)
                    s[i] = L.s[i];
            }
        }
        return *this;
    }
    ~Localitate() {
        delete[] s;
        s = nullptr;
    }
    SenzorPoluare* getSenzori() {
        SenzorPoluare* copie = new SenzorPoluare[nrSenzori];
        for (int i = 0;i<nrSenzori;i++)
            copie[i] = s[i];
        return copie;
    }
    int getNrSenzori() {
        return nrSenzori;
    }
    void setSenzori(SenzorPoluare* s, int nrSenzori) {
        if (s!= nullptr && nrSenzori > 0) {
            delete[] this->s;
            this->nrSenzori = nrSenzori;
            this->s = new SenzorPoluare[this->nrSenzori];
            for (int i = 0;i<nrSenzori;i++)
                this->s[i] = s[i];
        }
    }
};
string SenzorPoluare::producator = "airly";
int main() {
    int vector[]{1,9,9};
    SenzorPoluare s1(1,3,vector);
    SenzorPoluare s2;
    SenzorPoluare s3;
    s2 = s1;
    cout << s1.nivelMediuPoluare() << endl;
    s3.setAdresa("Aleea Zarandului");
    try {
       int b = s1 <= s3;
    }
    catch (int) {
       cout << "adrese diferite" << endl;
    }
    int c = s1 <= s2;
    cout << c << endl;
    SenzorPoluare vectorS[]{s1,s2,s3};
    Localitate L1("Oncesti",vectorS, 3);
    Localitate L2(L1);
    Localitate L3;
    L3 = L1;
    SenzorPoluare* v = L1.getSenzori();
    for (int i = 0;i<L1.getNrSenzori();i++)
        cout << i << ": " << v[i].getNrInregistrari() << endl;
    delete[] v;
    v= nullptr;
    s1.serializare();
    SenzorPoluare s4;
    s4.deserializare();
    cout << s4.getNrInregistrari();
    DispozitivMasurareInterfata* d = new SenzorPoluare;
    d = &s1;
    cout << d->nivelMediuPoluare();
}
