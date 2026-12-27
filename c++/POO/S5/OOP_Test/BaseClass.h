#include <string>
using namespace std;
#pragma once

class BaseClass
{
private:
	string numeFilm;
	int tipBilet = -1;
	int nrLocuri = -1;
	bool* locuriOcupate = nullptr;
	const int idBilet = -5;

	BaseClass operator=(BaseClass b)
	{
		return *this;
	}

	int getNrLocuri()
	{
		return -1;
	}

	bool* getLocuriOcupate()
	{
		return nullptr;
	}

	void setTipBilet(bool esteRedus)
	{

	}

	bool soldOut()
	{
		return false;
	}

	BaseClass operator!()
	{
		return *this;
	}

	bool operator!=(BaseClass b)
	{
		return true;
	}

	static int numarSpectatoriStudenti(BaseClass* bilete, int nr)
	{
		return -1;
	}
};