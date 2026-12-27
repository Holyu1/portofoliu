#include <iostream>
#include "BaseClass.h"
#include <string>
#pragma warning(disable:4996)
using namespace std;

enum TipBilet { unaCalatorie= 1, abonamentLunar = 10, abonamentAnual = 100};

//Puteti ignora derivarea (ajuta doar la testarea automata)
class BiletTransportComun : public BaseClass
{
private:
	char* titular = nullptr;
	bool validat;
	double pret;
	TipBilet tipBilet = unaCalatorie;
	const int serieUnica = 1;

public:

	BiletTransportComun()
	{
		titular = new char[7];
		strcpy_s(titular, 7, "Anonim");
		validat = false;
		pret = 0;
		tipBilet = unaCalatorie;
	}

	BiletTransportComun(const char* titular, bool validat, double pret, int tipBilet)
	{
		this->titular = new char[strlen(titular) + 1];
		strcpy_s(this->titular, strlen(titular) + 1, titular);
		this->validat = validat;
		this->pret = pret;
		if (tipBilet == 1)
		{
			this->tipBilet = unaCalatorie;
		}
		else 
			if (tipBilet == 10)
			{
				this->tipBilet = abonamentLunar;
			}
			else
				if (tipBilet == 100)
				{
					this->tipBilet = abonamentAnual;
				}
	}

	/*Creati getteri pentru campurile titular si serieUnica
	(denumiti getTitular si getSerieUnica)
		Getterul pentru titular va returna un deep copy*/
	char* getTitular()
	{
		char* copie = new char[strlen(titular) + 1];
		strcpy_s(copie, strlen(titular) + 1, titular);
		return copie;
	}

	const int getSerieUnica()
	{
		return serieUnica;
	}

	void setValidat(bool validatNou)
	{
		this->validat = validatNou;
	}

	BiletTransportComun(const BiletTransportComun& bilet)
	{
		if (bilet.titular != nullptr)
		{
			this->titular = new char[strlen(bilet.titular) + 1];
			strcpy_s(this->titular, strlen(bilet.titular) + 1, bilet.titular);
		}
		this->validat = bilet.validat;
		this->pret = bilet.pret;
		this->tipBilet = bilet.tipBilet;
	}

	~BiletTransportComun()
	{
		if (titular != nullptr)
		{
			delete[]titular;
		}
	}

	//signatura acestui operator se va modifica conform cerintelor
	BiletTransportComun& operator=(const BiletTransportComun& bilet)
	{
		if (this != &bilet)
		{
			if (titular != nullptr)
			{
				delete[]titular;
			}
			if (bilet.titular != nullptr)
			{
				this->titular = new char[strlen(bilet.titular) + 1];
				strcpy_s(titular, strlen(bilet.titular) + 1, bilet.titular);
			}
			else
			{
				this->titular = nullptr;
			}
			this->validat = bilet.validat;
			this->pret = bilet.pret;
			this->tipBilet = bilet.tipBilet;
		}
		return *this;
	}

	/*Adaugati in clasa metoda controlBilet() ce returneaza o valoare de tip bool
		ce este true in urmatoarele situatii :
	-daca biletul este de tip unaCalatorie, acesta trebuie sa fie si validat
		- daca biletul este de tip abonament lunar sau anual nu conteaza daca
		este validat sau nu*/
	bool controlBilet()
	{
		if (tipBilet == unaCalatorie && validat == true || (tipBilet == abonamentAnual || tipBilet == abonamentLunar))
			return true;
		return false;
	}

	/*Adaugati in clasa metoda statica numarContravenienti() ce primeste drept parametri
		un vector alocat dinamic de obiecte de tip BiletTransportComun si un intreg
		reprezentand numarul de elemente al vectorului - in aceasta ordine,
		metoda va returna un intreg reprezentand numarul de bilete nevalidate
		(se poate utiliza metoda creata anterior)*/
	static int numarContravenienti(BiletTransportComun* bilete, int nrBilete)
	{
		int bileteNevalidate = 0;
		if (bilete != nullptr && nrBilete > 0)
		{
			for (int i = 0; i < nrBilete; i++)
			{
				if (bilete[i].controlBilet() == false)
				{
					bileteNevalidate++;
				}
			}
		}
		return bileteNevalidate;
	}

	/*Supraincarcati operatorul de negatie
		Acesta va returna true daca biletul este validat
		(apelul va fi de forma !obiect)*/
	bool operator!()
	{
		if (controlBilet() == true)
		{
			return true;
		}
		return false;
	}

	/*Supraincarcati operatorul ==
		Apelul va fi de forma "bilet1 == bilet2"
		acesta va returna true daca toate campurile sunt egale
		exceptand campul serieUnica*/
	bool operator==(BiletTransportComun b)
	{
		if (strcmp(titular, b.titular) == 0 && validat == b.validat && pret == b.pret && tipBilet == b.tipBilet)
			return true;
		return false;
	}
};

int main()
{
	//Playgroud
	//Testati aici clasele, metodele, functiile dorite si folositi debugger-ul
	//pentru a rezolva eventualele probleme
}