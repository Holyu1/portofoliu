#include <iostream>
#include <cstring>
#include <fstream>
using namespace std;
class Persoana {
private:
    string nume = "";
    int varsta = 0;
    char* job = nullptr;
    int salariu = 0;
public:
    void serializare() {
        ofstream f("persoana.bin",ios::binary);
        int len = nume.length();
        f.write((char*)&len, sizeof(len));
        f.write(nume.c_str(),len+1);
        if (job!=nullptr) {
            len = strlen(job);
            f.write((char*)&len, sizeof(len));
            f.write(job,len+1);
        }else {
            len =0;
            f.write((char*)&len, sizeof(len));
        }
        f.close();
    }
    void deserializare() {
        ifstream f("persoana.bin", ios::binary);
        int len = 0;
        f.read((char*)&len, sizeof(len));
        char* temp = new char[len+1];
        f.read(temp, len+1);
        nume = temp;
        delete[] temp;
        temp = nullptr;
        len = 0;
        f.read((char*)&len, sizeof(len));
        delete[] job;
        if (len > 0) {
            job = new char[len+1];
            f.read(job, len+1);
        }else
            job = nullptr;
        f.close();
    }
    Persoana() {
    }
    Persoana(const char* nume, int varsta, const char* job, int salariu) {
        if (nume!=nullptr && varsta > 0 && job != nullptr) {
            this->job = new char[strlen(job) + 1];
            this->salariu = salariu;
            this->nume = nume;
            strcpy_s(this->job, strlen(job) + 1, job);
            this->varsta = varsta;
        }
    }
    ~Persoana() {
        delete[] job;
        job = nullptr;
    }
    Persoana(const Persoana& p) {
        if (p.varsta > 0 && p.job != nullptr) {
            nume = p.nume;
            job = new char[strlen(p.job) + 1];
            strcpy_s(job, strlen(p.job) + 1, p.job);
            salariu = p.salariu;
            varsta = p.varsta;
        }
    }
    Persoana& operator= (const Persoana& p) {
        if (this != &p) {
            if (p.varsta > 0 && p.job != nullptr) {
                nume = p.nume;
                job = new char[strlen(p.job) + 1];
                strcpy_s(job, strlen(p.job) + 1, p.job);
                salariu = p.salariu;
                varsta = p.varsta;
            }
        }
        return *this;
    }
    string getNume() {
        return nume;
    }
    friend istream& operator>>(istream&,Persoana&);
    friend ostream& operator<<(ostream&, const Persoana&);
    friend ofstream& operator<<(ofstream&, const Persoana&);
    friend ifstream& operator>>(ifstream&, Persoana&);
};
istream& operator>>(istream& in, Persoana& p) {
    in >> ws;
    cout << "Nume: "; getline(in,p.nume);
    delete[] p.job;
    p.job = new char[20];
    cout << "Job: "; in.getline(p.job, 19);
    cout << "Varsta: "; in >> p.varsta;
    cout << "Salariu: "; in >> p.salariu;
    in >> ws;
    return in;
}
ifstream& operator>>(ifstream& in, Persoana& p) {
    in >> ws;
    getline(in, p.nume);
    delete[] p.job;
    p.job = new char[20];
    in.getline(p.job, 19);
    in >> p.varsta;
    in >> p.salariu;
    in >> ws;
    return in;
}
ostream& operator<<(ostream& out, const Persoana& p) {
    out << p.nume << endl;
    out << p.job << endl;
    out << p.varsta << endl;
    out << p.salariu << endl;
    return out;
}
ofstream& operator<<(ofstream& out, const Persoana& p) {
    out << p.nume << endl;
    out << p.job << endl;
    out << p.varsta << endl;
    out << p.salariu << endl;
    return out;
}
class Student: public Persoana {
private:
    int an_studiu = 0;
    char* facultate = nullptr;
    float medie;
public:
    Student(): Persoana(nullptr,0,nullptr,0) {
        an_studiu = 0;
        facultate = nullptr;
        medie = 0;
    }
    Student(int an_studiu, const char* facultate, float medie, const char* nume, int varsta, const char* job, int salariu): Persoana(nume,varsta,job,salariu) {
        if (an_studiu > 0 && facultate != nullptr && medie > 0) {
            this->an_studiu = an_studiu;
            this->medie = medie;
            this->facultate = new char[strlen(facultate)+1];
            strcpy_s(this->facultate,strlen(facultate)+1,facultate);
        }
    }
    ~Student() {
        delete[] facultate;
        facultate = nullptr;
    }
    Student& operator=(const Student& s) {
        if (this!= &s) {
            Persoana::operator=(s);
            if (s.an_studiu > 0 && s.facultate != nullptr && s.medie > 0) {
                an_studiu = s.an_studiu;
                medie = s.medie;
                facultate = new char[strlen(s.facultate) + 1];
                strcpy_s(facultate, strlen(s.facultate) + 1, s.facultate);
            }
        }
        return *this;
    }
    Student(const Student& s): Persoana(s) {
        if (s.an_studiu > 0 && s.facultate != nullptr && s.medie > 0) {
            an_studiu = s.an_studiu;
            medie = s.medie;
            facultate = new char[strlen(s.facultate) + 1];
            strcpy_s(facultate, strlen(s.facultate) + 1, s.facultate);
        }
    }
    friend istream& operator>>(istream&, Student&);
    friend ostream& operator<<(ostream&, const Student&);
    friend ofstream& operator<<(ofstream&, const Student&);
    friend ifstream& operator>>(ifstream&, Student&);
};
istream& operator>> (istream& in, Student& s) {
    in >> (Persoana&) s;
    cout << "An studiu: " ; in >> s.an_studiu;
    delete[] s.facultate;
    s.facultate = new char[20];
    in >> ws;
    cout << "Facultate: "; in.getline(s.facultate, 19);
    cout << "Medie: "; in >> s.medie;
    return in;
}
// a = b <=> a.operator=(b)
// [], (), =, ->
// cout << a, a.operator<<(cin)
ostream& operator<< (ostream& out, const Student& s) {
    out << (Persoana&) s;
    out << s.an_studiu << endl;
    out << s.facultate << endl;
    out << s.medie << endl;
    return out;
}
ofstream& operator<<(ofstream& out, const Student& s) {
    out << (Persoana&) s;
    out << s.an_studiu << endl;
    out << s.facultate << endl;
    out << s.medie << endl;
    return out;
}
ifstream& operator>>(ifstream& in, Student& s) {
    in >> (Persoana&) s;
    in >> s.an_studiu;
    in >> ws;
    delete[] s.facultate;
    s.facultate = new char[20];
    in.getline(s.facultate, 19);
    in >> s.medie;
    in >> ws;
    return in;
}
int main() {
    Student s1(3,"CSIE",9.5,"Popescu Ion",21,"Student",2000);
    Student s2; // aici apeleaza constructorul implicit care trebuie creat
                // de mine deoarece am creat un constructor cu parametrii
                // si compilatorul nu il mai creeaza el singur
    s2 = s1;
    Student s3(s1); // sau Student s3 = s1 face aceeasi chestie
                      // apeleaza constructorul de copiere
    //Persoana p1;
    //cin >> p1;
   // cout << p1;
    Student s4;
   // cin >> s4;
   // cout << s4;
   // cout << "sf main";
    ifstream f2("studenti.txt");
    Student s5;
    f2 >> s5;
   // cout << s5;
    f2.close();
    Student s6;
    s5.serializare();
    s6.deserializare();
    cout << s6;
}

