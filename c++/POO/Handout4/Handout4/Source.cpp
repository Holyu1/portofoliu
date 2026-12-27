#include <iostream>
#include <string>
#include <cstring>
using namespace std;

class BiletTren
{
private:
	string plecare;
	string destinatie;
	int numarTren;
	double pret;
	int* locuriRezervate;
	char* numeCalator;
	char* nume;
	int nrLocuri; //numarul de elemente al vectorului de mai sus

public:
	BiletTren()
	{
		plecare = "Necunoscuta";
		destinatie = "Necunoscuta";
		numarTren = 0;
		pret = 50;
		locuriRezervate = nullptr;
		nrLocuri = 0;
		numeCalator = nullptr;
	}

	BiletTren(string plecare, string destinatie, double pret)
	{
		this->plecare = plecare;
		this->destinatie = destinatie;
		if (pret <= 0)
			this->pret = 50;
		else
			this->pret = pret;
		numarTren = 0;
		locuriRezervate = nullptr;
		nrLocuri = 0;
		numeCalator = nullptr;
	}

	BiletTren(string plecare, string destinatie, int* locuri, int nrLocuri)
	{
		this->plecare = plecare;
		this->destinatie = destinatie;
		numarTren = 0;
		numeCalator = nullptr;
		if (locuri != nullptr && nrLocuri > 0)
		{
			int i;
			this->nrLocuri = nrLocuri;
			locuriRezervate = new int[nrLocuri];
			for (i = 0; i <= nrLocuri - 1; i++)
				locuriRezervate[i] = locuri[i];
			pret = 50 * nrLocuri;
		}
		else
		{
			locuriRezervate = nullptr;
			this->nrLocuri = 0;
			pret = 50;
		}
	}
	~BiletTren()
	{
		delete[] locuriRezervate;
		locuriRezervate = nullptr;
		delete[] numeCalator;
		numeCalator = nullptr;
	}
	BiletTren(const BiletTren& b)
	{
		plecare = b.plecare;
		destinatie = b.destinatie;
		numarTren = b.numarTren;
		pret = b.pret;
		nrLocuri = b.nrLocuri;
		delete[] locuriRezervate;
		locuriRezervate = new int[nrLocuri];
		if (nrLocuri != 0)
			for (int i = 0; i <= nrLocuri - 1; i++)
				locuriRezervate[i] = b.locuriRezervate[i];
		else
			locuriRezervate = nullptr;
		delete[] numeCalator;
		if (b.numeCalator == nullptr)
			numeCalator = nullptr;
		else
		{
			numeCalator = new char[strlen(b.numeCalator) + 1];
			strcpy_s(numeCalator, strlen(b.numeCalator) + 1, b.numeCalator);
		}
	}
	string getDestinatie()
	{
		return destinatie;
	}

	void setDestinatie(string destinatie)
	{
		if (destinatie.length() >= 3 && destinatie != plecare)
			this->destinatie = destinatie;
	}

	int getNrLocuri()
	{
		return nrLocuri;
	}

	int* getLocuriRezervate()
	{
		if (nrLocuri == 0)
			return nullptr;
		else
		{
			int* copie = new int[nrLocuri];
			int i;
			for (i = 0; i <= nrLocuri - 1; i++)
				copie[i] = locuriRezervate[i];
			return copie;
		}
		
	}

	void setLocuriRezervate(int* locuri, int nrLocuri)
	{
		if (locuri != nullptr && nrLocuri > 0)
		{
			int i,ok=1;
			for(i=0;i<= nrLocuri - 1; i++)
				if (locuri[i] < 1 || locuri[i] > 80)
				{
					ok = 0;
					i = nrLocuri;
				}
			if (ok == 1)
			{
				delete[] locuriRezervate;
				this->nrLocuri = nrLocuri;
				pret = 50 * nrLocuri;
				locuriRezervate = new int[nrLocuri];
				for (i = 0; i <= nrLocuri - 1; i++)
					locuriRezervate[i] = locuri[i];
			}

		}
	}

	char* getNumeCalator()
	{
		if (numeCalator == nullptr)
			return nullptr;
		else
		{
			char* copie = new char[strlen(numeCalator) + 1];
			strcpy_s(copie, strlen(numeCalator) + 1, numeCalator);
			return copie;
		}
	}

	void setNumeCalator(const char* nume)
	{
		if (nume != nullptr && strlen(nume) >= 3)
		{
			delete[] numeCalator;
			numeCalator = new char[strlen(nume) + 1];
			strcpy_s(numeCalator, strlen(nume) + 1, nume);
		}
	}
	char* adresaInceputNumeCalator()
	{
		return &numeCalator[0];
	}
};

//ATENTIE!!!
//Sunt punctate doar solutiile originale si individuale
//Orice incercare de frauda va duce la pierderea intregului punctaj de la seminar
//Signatura functiilor nu se poate modifica, doar continutul lor

//PRECIZARI GENERALE
// - memoria dinamica se aloca OBLIGATORIU cu new[] si se elibereaza cu delete[]
//   (testele numara alocarile si verifica faptul ca nu exista memorie neeliberata)
// - nu folositi atribuirea intre obiecte (a = b); operatorul= va fi implementat in viitor
// - in Visual Studio, functiile strcpy, strcat genereaza erori de compilare
//   folositi variantele sigure: strcpy_s, strcat_s

//---------------------------------------------------------------

//1. Modificati constructorul implicit din clasa BiletTren de mai sus
//acesta va initializa plecarea cu "Necunoscuta", destinatia cu "Necunoscuta",
//numarul trenului cu 0, pretul cu 50, vectorul de locuri cu nullptr si nrLocuri cu 0

//---------------------------------------------------------------

//2. Modificati constructorul cu 3 parametri: plecare, destinatie, pret
//acesta va initializa cele 3 atribute cu valorile primite
//Daca pretul primit este <= 0, pretul se va seta la valoarea implicita (50)
//Restul atributelor nu trebuie sa ramana neinitializate si vor primi aceleasi valori implicite ca mai sus

//---------------------------------------------------------------

//3. Modificati constructorul cu 4 parametri: plecare, destinatie, locuri, nrLocuri
//Vectorul de locuri se copiaza IN PROFUNZIME (se aloca o zona noua de memorie)
//Pretul biletului se calculeaza ca fiind 50 de lei pentru fiecare loc rezervat
//Daca vectorul primit este nullptr sau nrLocuri <= 0, biletul nu are locuri rezervate:
//vectorul de locuri va fi nullptr, nrLocuri 0, iar pretul are valoarea implicita (50)
//Constructorul nu va lasa atribute neinitializate (numarTren primeste valoarea implicita)

//---------------------------------------------------------------

//4. Adaugati un destructor in clasa care sterge zonele de memorie anterior alocate
//acesta va seta pointerii pe nullptr dupa ce face stergerea

//---------------------------------------------------------------

//5. Adaugati clasei un constructor de copiere astfel incat
//sa se realizeze o copie in profunzime (deep copy) a obiectelor
//Constructorul de copiere trebuie sa functioneze si pentru bilete fara locuri rezervate

//---------------------------------------------------------------

//6. Modificati metodele de acces (getter si setter) pentru atributul destinatie
//Setter-ul va accepta doar destinatii cu o lungime de cel putin 3 caractere
//si diferite de statia de plecare
//in caz contrar destinatia ramane cea existenta

//---------------------------------------------------------------

//7. Modificati getter-ul pentru vectorul de locuri rezervate
//Getter-ul va returna o COPIE a vectorului din clasa (alocata cu new[])
//sau nullptr daca biletul nu are locuri rezervate
//Modificati si getter-ul pentru numarul de locuri

//---------------------------------------------------------------

//8. Modificati setter-ul pentru vectorul de locuri rezervate
//acesta va modifica simultan vectorul si numarul de elemente si va recalcula pretul (50 de lei / loc)
//Setter-ul accepta doar vectori nenuli, cu numar de elemente mai mare decat 0
//si in care toate locurile sunt numere intre 1 si 80 (inclusiv); altfel biletul ramane nemodificat
//Setter-ul realizeaza o copie in profunzime si elibereaza vectorul vechi

//---------------------------------------------------------------

//9. Adaugati un camp de tip char* in clasa numit numeCalator
//modificati getter-ul si setter-ul din clasa pentru a returna, respectiv a modifica valoarea acestui camp
//Getter-ul returneaza o COPIE a numelui (alocata cu new[]) sau nullptr daca biletul nu are nume
//Setter-ul copiaza IN PROFUNZIME numele primit, doar daca acesta nu este nullptr
//si are cel putin 3 caractere; altfel numele ramane neschimbat
//Metoda adresaInceputNumeCalator intoarce adresa primului caracter din campul numeCalator
//(da, nu e neaparat safe, dar e necesar pentru test)

//---------------------------------------------------------------

//10. Modificati constructorii, destructorul si setter-ul pentru nume
//astfel incat clasa sa gestioneze corect noul camp:
// - toti constructorii initializeaza numeCalator cu nullptr
// - constructorul de copiere copiaza numele in profunzime
// - destructorul elibereaza memoria ocupata de nume
// - setter-ul elibereaza numele vechi inainte de a-l retine pe cel nou

int main()
{
	//Playground
	//Testati aici functiile dorite si folositi debugger-ul pentru eventualele probleme
}