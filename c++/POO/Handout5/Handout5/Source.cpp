#include <iostream>
#include <string>
#include <cstring>
using namespace std;

//Clasa Acumulator este deja implementata si NU trebuie modificata
class Acumulator
{
private:
	string producator;
	int autonomieKm; //numarul maxim de km care pot fi parcursi cu o incarcare completa

public:
	Acumulator() : producator("Necunoscut"), autonomieKm(0)
	{
	}

	Acumulator(string producator, int autonomieKm) : producator(producator), autonomieKm(autonomieKm)
	{
	}

	string getProducator()
	{
		return producator;
	}

	int getAutonomieKm()
	{
		return autonomieKm;
	}
};

class BicicletaElectrica
{
private:
	const int numarCadru;
	char* producator = nullptr; //initializat cu nullptr doar pentru ca testele sa nu se blocheze inainte de rezolvare
	int kmParcursi; //km parcursi de la ultima incarcare a acumulatorului
	static string tipBicicleta;
	Acumulator acum;

public:
	BicicletaElectrica() : numarCadru(1)
	{
		producator = new char[strlen("Necunoscut") + 1];
		strcpy_s(producator, strlen("Necunoscut") + 1, "Necunoscut");
		kmParcursi = 0;
	}

	BicicletaElectrica(int numarCadru, const char* producator, int kmParcursi) : numarCadru(numarCadru)
	{
		if (kmParcursi < 0)
			this->kmParcursi = 0;
		else
			this->kmParcursi = kmParcursi;
		if (producator == nullptr || producator[0] == '\0')
		{
			this->producator = new char[strlen("Necunoscut") + 1];
			strcpy_s(this->producator, strlen("Necunoscut") + 1, "Necunoscut");
		}
		else
		{
			this->producator = new char[strlen(producator) + 1];
			strcpy_s(this->producator, strlen(producator) + 1, producator);
		}
	}
	~BicicletaElectrica()
	{
		delete[] producator;
		producator = nullptr;
	}
	BicicletaElectrica(BicicletaElectrica& b) : numarCadru(b.numarCadru)
	{
		producator = new char[strlen(b.producator) + 1];
		strcpy_s(producator, strlen(b.producator) + 1, b.producator);
		kmParcursi = b.kmParcursi;
		acum = b.acum;
	}
	BicicletaElectrica& operator=(const BicicletaElectrica& b)
	{
		if (this != &b)
		{
			delete[] producator;
			producator = new char[strlen(b.producator) + 1];
			strcpy_s(producator, strlen(b.producator) + 1, b.producator);
			kmParcursi = b.kmParcursi;
			acum = b.acum;
		}
		return *this;
	}

	static string getTipBicicleta()
	{
		return tipBicicleta;
	}

	static void setTipBicicleta(string tipBicicleta)
	{
		if (tipBicicleta == "Urbana" || tipBicicleta == "Pliabila" || tipBicicleta == "MTB")
			BicicletaElectrica::tipBicicleta = tipBicicleta;
	}

	static long getTotalKmPerProducator(BicicletaElectrica* biciclete, int nrBiciclete, const char* producator)
	{
		long sum = 0;
		int i, j;
		int ok;
		if (biciclete == nullptr || producator == nullptr || nrBiciclete <= 0)
			return 0;
		for (i = 0; i < nrBiciclete; i++) {
			ok = 1;
			for (j = 0; j < strlen(producator) && ok == 1; j++)
				if (strlen(producator) != strlen(biciclete[i].producator))
					ok = 0;
				else if (producator[j] != biciclete[i].producator[j])
					if (producator[j] >= 'a' && producator[j] <= 'z') {
						if (biciclete[i].producator[j] + 32 != producator[j])
							ok = 0;
					}
					else if (producator[j] >= 'A' && producator[j] <= 'Z')
						if (biciclete[i].producator[j] - 32 != producator[j])
							ok = 0;
					
			if (ok == 1)
				sum = sum + biciclete[i].kmParcursi;
		}
		return sum;
	}

	void setAcumulator(Acumulator a)
	{
		if (a.getAutonomieKm() > 0)
			acum = a;
	}

	Acumulator getAcumulator()
	{
		return acum;
	}

	int getKmRamasi()
	{
		int kmRamasi = acum.getAutonomieKm() - kmParcursi - 5;
		if (kmRamasi < 0)
			return 0;
		else
			return kmRamasi;

	}
};
string BicicletaElectrica::tipBicicleta = "Urbana";

//ATENTIE!!!
//Sunt punctate doar solutiile originale si individuale
//Orice incercare de frauda va duce la pierderea intregului punctaj de la seminar
//Signatura functiilor nu se poate modifica, doar continutul lor

//PRECIZARI GENERALE
// - in clase se respecta notatia camelCase pentru atribute si metode
// - memoria dinamica se aloca OBLIGATORIU cu new[] si se elibereaza cu delete[]
//   (testele numara alocarile si verifica faptul ca nu exista memorie neeliberata)
// - in Visual Studio, functiile strcpy, strcat sunt functii nesigure
//   folositi variantele sigure: strcpy_s, strcat_s
// - ATENTIE la atributul constant: el poate fi initializat DOAR in lista de initializare
//   a constructorilor; daca un constructor nu compileaza, NICIUN test nu va rula

//--------------------------------------------------------------------------------

//1. Modificati constructorul implicit din clasa BicicletaElectrica de mai sus
//acesta va initializa:
// - numarul de cadru cu 1 (folosind lista de initializare)
// - producatorul cu sirul de caractere "Necunoscut" (alocat dinamic, cu new[])
// - numarul de km parcursi cu 0

//--------------------------------------------------------------------------------

//2. Modificati constructorul cu 3 parametri: numarCadru, producator, kmParcursi
//acesta va initializa cele 3 atribute cu valorile primite
//Producatorul se copiaza IN PROFUNZIME; daca acesta este nullptr sau sir vid, se va folosi "Necunoscut"
//Daca numarul de km primit este negativ, kmParcursi se va seta la 0
//Atributul constant nu va mai fi initializat la definire, ci doar in lista de initializare

//--------------------------------------------------------------------------------

//3. Adaugati un destructor in clasa pentru a dezaloca campul(urile) alocate dinamic

//--------------------------------------------------------------------------------

//4. Adaugati clasei un constructor de copiere astfel incat
//sa se realizeze o copie in profunzime (deep copy) a obiectelor
//se va realiza si copierea campului constant

//--------------------------------------------------------------------------------

//5. Modificati supraincarcarea pentru operator=
//aceasta va realiza o copie in profunzime (deep copy) a obiectelor si va elibera memoria veche
//Campul constant NU poate fi modificat, deci numarul de cadru ramane cel al obiectului din stanga
//Operatorul accepta apeluri in cascada (ex: c = b = a)
//si functioneaza corect si la auto-atribuire (ex: a = a)

//--------------------------------------------------------------------------------

//6. Initializati membrul static tipBicicleta cu valoarea "Urbana"

//--------------------------------------------------------------------------------

//7. Modificati metodele de acces pentru campul static
//astfel incat acestea sa permita obtinerea si modificarea valorii acestui camp
//Setter-ul accepta DOAR una dintre valorile: "Urbana", "Pliabila", "MTB"
//pentru orice alta valoare, tipul ramane neschimbat

//--------------------------------------------------------------------------------

//8. Modificati metoda getTotalKmPerProducator pentru a returna numarul total de km
//parcursi de toate bicicletele din vectorul primit ca parametru
//care sunt produse de producatorul primit drept parametru
//Numele producatorilor NU tin cont de litere mari / litere mici ("Cube", "CUBE" si "cube" sunt acelasi producator)
//De ex daca avem 3 biciclete: "Cube" - 120 km, "Giant" - 150 km, "CUBE" - 170 km
//functia va returna 290 de km daca primeste ca parametru producatorul "cube"
//si 150 de km daca primeste ca parametru producatorul "Giant"
//pentru orice alt producator functia va returna 0
//Daca vectorul sau producatorul sunt nullptr, sau nrBiciclete <= 0, functia returneaza 0

//--------------------------------------------------------------------------------

//9. Modelati o relatie de compunere intre clasa Acumulator si clasa BicicletaElectrica
//astfel incat sa reiasa faptul ca BicicletaElectrica are (foloseste) un Acumulator
//Modificati metoda setAcumulator astfel incat sa puteti schimba acumulatorul curent al bicicletei
//cu cel primit drept parametru, DOAR daca acesta are o autonomie strict pozitiva
//(altfel acumulatorul ramane neschimbat), si metoda getAcumulator pentru a returna acumulatorul curent
//Constructorul de copiere si operator= vor copia si acumulatorul

//--------------------------------------------------------------------------------

//10. Modificati metoda getKmRamasi astfel incat sa returneze numarul de km
//pe care bicicleta ii mai poate parcurge pana la descarcarea acumulatorului,
//avand in vedere autonomia acumulatorului curent si km parcursi de la ultima incarcare
//Bicicleta pastreaza o rezerva de siguranta de 5 km, care nu se ia in calcul:
//kmRamasi = autonomie - kmParcursi - 5
//Functia nu poate returna o valoare negativa; in acest caz va returna 0

int main()
{
	//Playground
	//Testati aici functiile dorite si folositi debugger-ul pentru eventualele probleme
	//Test here the functions that you need and use the debugger to identify the problems
	
}