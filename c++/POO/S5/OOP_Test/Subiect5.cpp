#include <iostream>
#include "BaseClass.h"
using namespace std;

enum TipBilet {pretIntreg = 100, reducereStudent = 50};

//Puteti ignora derivarea (ajuta doar la testarea automata)
class BiletFilm : public BaseClass
{
private:
	string numeFilm;
	TipBilet tipBilet = pretIntreg;
	int nrLocuri;
	bool* locuriOcupate;
	const int idBilet = 0;
public:
	BiletFilm(): idBilet (1)
	{
		numeFilm = "N/A";
		nrLocuri = 0;
		locuriOcupate = nullptr;
		tipBilet = pretIntreg;
	}

	BiletFilm(int idBilet, int nrLocuri, bool* locuriOcupate): idBilet(idBilet)
	{
		numeFilm = "N/A";
		tipBilet = pretIntreg;
		if (nrLocuri <= 0 || locuriOcupate == nullptr)
		{
			this->nrLocuri = 0;
			this->locuriOcupate = nullptr;
		}
		else
		{
			this->nrLocuri = nrLocuri;
			this->locuriOcupate = new bool[this->nrLocuri];
			for (int i = 0; i < nrLocuri; i++)
				this->locuriOcupate[i] = locuriOcupate[i];
		}
	}
	BiletFilm(const BiletFilm& B): idBilet(B.idBilet)
	{
		numeFilm = B.numeFilm;
		tipBilet = B.tipBilet;
		if (B.nrLocuri <= 0 || B.locuriOcupate == nullptr)
		{
			nrLocuri = 0;
			locuriOcupate = nullptr;
		}
		else
		{
			nrLocuri = B.nrLocuri;
			locuriOcupate = new bool[nrLocuri];
			for (int i = 0; i < nrLocuri; i++)
				locuriOcupate[i] = B.locuriOcupate[i];
		}
	}
	~BiletFilm()
	{
		delete[] locuriOcupate;
		locuriOcupate = nullptr;
	}
	int getNrLocuri()
	{
		return nrLocuri;
	}
	bool* getLocuriOcupate()
	{
		bool* copie = new bool[nrLocuri];
		for (int i = 0; i < nrLocuri; i++)
			copie[i] = locuriOcupate[i];
		return copie;
	}
	void setTipBilet(bool esteRedus)
	{
		if (esteRedus == true)
			tipBilet = reducereStudent;
		else
			tipBilet = pretIntreg;
	}
	//signatura acestui operator se va modifica conform cerintelor
	BiletFilm operator=(BiletFilm& B)
	{
		if (this != &B)
		{
			numeFilm = B.numeFilm;
			tipBilet = B.tipBilet;
			if (B.nrLocuri <= 0 || B.locuriOcupate == nullptr)
			{
				nrLocuri = 0;
				locuriOcupate = nullptr;
			}
			else
			{
				nrLocuri = B.nrLocuri;
				delete[] locuriOcupate;
				locuriOcupate = new bool[nrLocuri];
				for (int i = 0; i < nrLocuri; i++)
					locuriOcupate[i] = B.locuriOcupate[i];
			}
		}
		return *this;
	}
	bool soldOut()
	{
		if (locuriOcupate == nullptr) return true;
		for (int i = 0; i < nrLocuri; i++)
			if (locuriOcupate[i] == false)
				return false;
		return true;
	}
	static int numarSpectatoriStudenti(BiletFilm* v, int n)
	{
		int k = 0;
		if (v == nullptr || n <= 0)
			return 0;
		for (int i = 0; i < n; i++)
			if (v[i].tipBilet == reducereStudent)
				k++;
		return k;
	}
	BiletFilm operator!()
	{
		BiletFilm copie(*this);
		if (copie.tipBilet == pretIntreg)
			copie.tipBilet = reducereStudent;
		else if (copie.tipBilet == reducereStudent)
			copie.tipBilet = pretIntreg;
		return copie;
	}
	bool operator!=(const BiletFilm& B)
	{
		if (numeFilm != B.numeFilm)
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