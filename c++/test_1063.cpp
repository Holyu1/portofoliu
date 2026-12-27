#include <iostream>
#include <fstream>
#include <string>
#include <cstring>
using namespace std;
enum TipSticker {normal = 10, auriu = 30};
class StickerDeColectie {
private:
    char* cod;
    TipSticker tipSticker = normal;
    int nrExemplare;
    string denumireSticker ="Abc";
    static string denumireAlbum;
public:
    void serializare() {
        ofstream f("fisier.bin",ios::binary);
        if (f.is_open()){
            int len;
            if (cod==nullptr)
                len = 0;
            else
                len = strlen(cod);
            f.write((char*)&len,sizeof(len));
            f.write("|\0",2);
            f.write(cod,len+1);
            f.write("|\0",2);
            f.write((char*)&tipSticker,sizeof(tipSticker));
            f.write("|\0",2);
            f.write((char*)&nrExemplare,sizeof(nrExemplare));
            f.write("|\0",2);
            len = denumireSticker.length();
            f.write((char*)&len,sizeof(len));
            f.write("|\0",2);
            f.write(denumireSticker.c_str(),len+1);
            f.close();
        }
    }
    void deserializare() {
        int len;
        ifstream f("fisier.bin",ios::binary);
        if (f.is_open()) {
            char* aux = new char[2];
            f.read((char*)&len,sizeof(len));
            f.read(aux,2);
            delete[] cod;
            if (len > 0) {
                cod = new char[len+1];
                f.read(cod,len+1);
                f.read(aux,2);
            }else
                cod = nullptr;
            len = 0;
            f.read((char*)&tipSticker,sizeof(tipSticker));
            f.read(aux,2);
            f.read((char*)&nrExemplare,sizeof(nrExemplare));
            f.read(aux,2);
            f.read((char*)&len,sizeof(len));
            f.read(aux,2);
            if (len > 0){
                char* buffer = new char[len+1];
                f.read(buffer,len+1);
                f.read(aux,2);
                denumireSticker = buffer;
                delete[] buffer;
                buffer =nullptr;
            }
            f.close();
        }
    }
    StickerDeColectie() {
        cod = new char[4];
        strcpy_s(cod,4,"N/A");
        tipSticker = normal;
        nrExemplare = 0;
    }
    StickerDeColectie(const char* cod, TipSticker tipSticker, int nrExemplare) {
        if (cod!=nullptr) {
            this->cod = new char[strlen(cod)+1];
            strcpy_s(this->cod,strlen(cod)+1,cod);
        }else
            this->cod = nullptr;
        this->tipSticker = tipSticker;
        this->nrExemplare = nrExemplare;
    }
    string getCod() {
        if (cod==nullptr)
            return "";
        return cod;
    }
    int getNrExemplare() {
        return nrExemplare;
    }
    void setTipSticker(bool esteNormal) {
        if (esteNormal == true)
            tipSticker = normal;
        else
            tipSticker = auriu;
    }
    StickerDeColectie(const StickerDeColectie& s) {
        if (s.cod==nullptr)
            cod = nullptr;
        else {
            cod = new char[strlen(s.cod)+1];
            strcpy_s(cod,strlen(s.cod)+1,s.cod);
        }
        tipSticker = s.tipSticker;
        nrExemplare = s.nrExemplare;
    }
    ~StickerDeColectie() {
        delete[] cod;
        cod = nullptr;
    }
    StickerDeColectie& operator= (const StickerDeColectie& s) {
        if (this!= &s) {
            if (s.cod==nullptr)
                cod = nullptr;
            else {
                delete[] cod;
                cod = new char[strlen(s.cod)+1];
                strcpy_s(cod,strlen(s.cod)+1,s.cod);
            }
            tipSticker = s.tipSticker;
            nrExemplare = s.nrExemplare;
        }
        return *this;
    }
    StickerDeColectie operator!() {
        StickerDeColectie copie = *this;
        if (copie.tipSticker == normal)
            copie.tipSticker = auriu;
        else
            copie.tipSticker = normal;
        return copie;
    }
};
class AlbumStickere {
public:
    StickerDeColectie stickere[360];
    unsigned int nrStickere;
    AlbumStickere() {
          ///
    }
    AlbumStickere(StickerDeColectie* stickere, unsigned int nrStickere) {
        //if (stickere==nullptr || nrStickere != 360)
         //   throw exception("invalid nrStickere sau stickere");
       // else {
            this->nrStickere = nrStickere;
            for (int i = 0;i < nrStickere;i++)
                this->stickere[i] = stickere[i];
        //}
    }
    void scrieInFisier(string numeFisier) {
        ofstream f(numeFisier);
        if (f.is_open()) {
            for (int i = 0;i<nrStickere;i++)
                f << stickere[i].getCod() << " " << stickere[i].getNrExemplare() << endl;
        }
        f.close();
    }
};
/*bool testareTratareExceptie() {
    try {
        AlbumStickere a1(nullptr,361);
        return false;
    }
    catch (const exception& e) {
        return true;
    }
}
*/
string StickerDeColectie::denumireAlbum = "";
int main() {
    StickerDeColectie s1("12345", normal, 10);
    //cout << s1.getCod() << endl;
    StickerDeColectie s2(s1);
    StickerDeColectie s3 = !s1;
    StickerDeColectie s[] {s1,s2,s3};
    AlbumStickere a1(s,3);
    a1.scrieInFisier("test.txt");
    //s1.serializare();
    s2.deserializare();
}