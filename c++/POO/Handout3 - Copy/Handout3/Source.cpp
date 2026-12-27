#include <iostream>
#include <string>
#include <cstring>
using namespace std;

//ATENTIE!!!
//Sunt punctate doar solutiile originale si individuale
//Orice incercare de frauda va duce la pierderea intregului punctaj de la seminar
//Signatura functiilor nu se poate modifica, doar continutul lor (exceptie: exercitiul 1)

//PRECIZARI GENERALE
// - memoria se aloca OBLIGATORIU cu new[] si se elibereaza cu delete[]
// - in Visual Studio, functiile strcpy, strcat, sprintf genereaza eroare (functii nesigure)
//   folositi variantele sigure: strcpy_s, strcat_s, sprintf_s

int numarAutoturismeCasate = 0;

enum tipCombustibil { necunoscut = 0, benzina = 10, motorina = 20, electric = 30, hibrid = 40 };

class Autoturism
{
public:
	string marca;
	string model;
	int putere;
	int anFabricatie;
	double pret;
	char numarInmatriculare[10];

	Autoturism()
	{
		marca = "Necunoscuta";
		model = "Necunoscut";
		putere = 100;
		anFabricatie = 2010;
		pret = 15000;
		strcpy_s(numarInmatriculare, 10, "");

	}
	~Autoturism()
	{
		numarAutoturismeCasate++;
	}


	Autoturism(string marca, string model, int putere, int anFabricatie)
	{
		this->marca = marca;
		this->model = model;
		if (putere < 0)
			this->putere = 0;
		else
			this->putere = putere;

		this->anFabricatie = anFabricatie;
		pret = 10000 + 50 * this->putere;
		strcpy_s(numarInmatriculare, 10, "");
	}

	void aplicaDiscount(int procent)
	{
		if (procent >= 5 && procent <= 40)
		{
			double valDisc = (double)procent / 100 * pret;
			pret = pret - valDisc;
		}
	}

	void seteazaNumarInmatriculare(const char* numar)
	{
		if (numar != nullptr && strlen(numar) <= 9)
			strcpy_s(this->numarInmatriculare, 10, numar);

	}

	char* obtineNumarInmatriculare()
	{
		char* v = new char[strlen(numarInmatriculare) + 1];
		strcpy_s(v, strlen(numarInmatriculare) + 1, numarInmatriculare);
		return v;

	}
};


//1. Trei masini aflate pe trei locuri de parcare alaturate isi schimba locurile prin rotatie:
//loc1 primeste valoarea lui loc2, loc2 primeste valoarea lui loc3, iar loc3 primeste valoarea lui loc1
//ex: daca inainte de apel loc1 = 1, loc2 = 2, loc3 = 3, dupa apel loc1 = 2, loc2 = 3, loc3 = 1
//Modificati modalitatea de transmitere a parametrilor astfel incat valorile
//sa fie modificate la iesirea din functie
//apelul se va face de forma: rotire_locuri_parcare(x, y, z), unde x, y si z sunt 3 intregi
//Observatie: signatura acestei functii TREBUIE modificata
void rotire_locuri_parcare(int& loc1, int& loc2, int& loc3)
{
	int aux = loc1;
	loc1 = loc2;
	loc2 = loc3;
	loc3 = aux;

}

//2. Functia de mai jos returneaza o variabila de tipul enumeratie tipCombustibil (definit mai sus)
//Modificati enum-ul astfel incat acesta sa aiba cinci valori posibile:
//0 - necunoscut, 10 - benzina, 20 - motorina, 30 - electric, 40 - hibrid
//Functia primeste drept parametru un string ("benzina", "motorina", "electric" sau "hibrid")
//si returneaza valoarea din enum corespunzatoare acestuia
//Pentru orice alt string primit, functia returneaza valoarea necunoscut
tipCombustibil determinare_combustibil(string tip)
{
	if (tip == "benzina")  return tipCombustibil::benzina;
	if (tip == "motorina")  return tipCombustibil::motorina;
	if (tip == "electric")  return tipCombustibil::electric;
	if (tip == "hibrid")  return tipCombustibil::hibrid;


	return tipCombustibil::necunoscut;
}



//3. Modificati constructorul implicit din clasa Autoturism de mai sus
//acesta va initializa marca cu "Necunoscuta", modelul cu "Necunoscut",
//puterea cu 100, anul de fabricatie cu 2010 si pretul cu 15000

//------------------------------------

//4. Modificati constructorul cu 4 parametri: marca, model, putere, anFabricatie
//acesta va initializa cele 4 atribute cu valorile primite
//Daca puterea primita este negativa, puterea se va seta la 0
//Pretul se calculeaza dupa formula: pret = 10000 + 50 * putere
//(folosind puterea deja validata)

//------------------------------------

//5. Modificati metoda aplicaDiscount pentru a acorda un discount din pret
//discountul este exprimat in procente si poate fi intre 5% si 40% (inclusiv)
//metoda modifica pretul cu valoarea sa dupa aplicarea discountului
//Pentru un procent in afara intervalului, pretul ramane neschimbat
//Discounturile succesive se aplica pe rand, fiecare la pretul curent

//------------------------------------

//6. Adaugati un destructor in clasa care incrementeaza (creste cu 1)
//variabila globala numarAutoturismeCasate

//------------------------------------

//7. Adaugati clasei un atribut nou numit numarInmatriculare
//acesta este un sir de caractere alocat STATIC, care poate retine maxim 9 caractere
//(la care se adauga terminatorul de sir '\0')
//Ambii constructori vor initializa numarul de inmatriculare cu sirul vid ""
//Modificati metodele seteazaNumarInmatriculare si obtineNumarInmatriculare
//astfel incat sa modifice, respectiv sa returneze valoarea acestui nou atribut
//Metoda seteazaNumarInmatriculare modifica numarul DOAR daca valoarea primita
//nu este nullptr si are cel mult 9 caractere; altfel numarul ramane neschimbat

//------------------------------------

//8. Functia de mai jos primeste drept parametri un vector static de masini
//reprezentand o flota de autoturisme, numarul sau de elemente si o marca
//Calculati si returnati valoarea totala a masinilor din flota care au marca primita
//(prin adunarea preturilor acestora)
//Daca nicio masina nu are marca primita sau nrMasini <= 0, functia returneaza 0
double valoare_flota_marca(Autoturism masini[], int nrMasini, string marca)
{
	if (marca == "" || nrMasini <= 0)
		return 0;

	double valTot = 0;
	for (int i = 0; i < nrMasini; i++)
	{
		if (masini[i].marca == marca)
			valTot += masini[i].pret;
	}
	return valTot;

}

//9. Functia de mai jos primeste drept parametri un vector alocat dinamic
//de pointeri la Autoturism impreuna cu numarul de elemente
//Unele elemente ale vectorului pot fi nullptr; acestea se ignora
//Returnati ADRESA (pointerul) celei mai puternice masini din vector
//Daca mai multe masini au aceeasi putere maxima, se returneaza prima dintre ele
//Daca vectorul este nullptr, nrMasini <= 0 sau toate elementele sunt nullptr, returnati nullptr
Autoturism* cea_mai_puternica_masina(Autoturism** vector, int nrMasini)
{
	if (vector == nullptr || nrMasini <= 0)
		return nullptr;

	Autoturism* puternica = nullptr;
	int max = vector[0];
	for (int i = 1; i < nrMasini; i++)
		if (vector[i] != nullptr && vector[i]->putere > max)
		{
			max = vector[i]->putere;
			puternica = vector[i];
		}

	return puternica;

}

//10. Functia de mai jos primeste drept parametri o matrice de pointeri la Autoturism
//impreuna cu numarul de linii si de coloane
//Matricea reprezinta modul in care sunt dispuse masinile intr-o parcare
//Un element nullptr inseamna ca pe acel loc de parcare nu se afla nicio masina
//Functia va returna harta parcarii: o matrice de intregi alocata dinamic
//(new int*[nrLinii], apoi new int[nrColoane] pentru fiecare linie), in care
//fiecare element contine puterea masinii parcate pe acel loc, sau -1 pentru un loc liber
//ex: pentru o parcare cu 2 linii si 3 coloane, rezultatul poate fi
//100  -1  60
// -1 160  -1
//Explicatii: pe prima linie sunt parcate 2 masini cu putere de 100, respectiv 60 cai putere,
//iar locul din mijloc este liber; pe a doua linie este parcata o singura masina, de 160 cai putere
//Daca matricea este nullptr sau dimensiunile sunt <= 0, returnati nullptr
int** harta_parcare(Autoturism*** parcare, int nrLinii, int nrColoane)
{
	if (parcare == nullptr || nrLinii <= 0 || nrColoane <= 0)
		return nullptr;

	int** harta = new int* [nrLinii];

	for (int i = 0; i < nrLinii; i++)
	{
		harta[i] = new int[nrColoane];

		for (int j = 0; j < nrColoane; j++)
		{
			if (parcare[i][j] == nullptr)
				harta[i][j] = -1;
			else
				harta[i][j] = parcare[i][j]->putere;
		}
	}

	return harta;

}

int main()
{
	//Playground
	//Testati aici functiile dorite si folositi debugger-ul pentru eventualele probleme
}