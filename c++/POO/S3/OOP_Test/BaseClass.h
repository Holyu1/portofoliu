#include <string>
using namespace std;
#pragma once

class BaseClass
{
private:
	short indicativ = -1;
	int tipMijlocTransport = -1;
	int nrStatii = -1;
	float* distante = nullptr;
	static string denumireSocietateTransport;

	BaseClass operator=(BaseClass b)
	{
		return *this;
	}

	int getNrStatii()
	{
		return -1;
	}

	float* getDistante()
	{
		return nullptr;
	}

	void setTipMijlocTransport(string tip)
	{

	}

	double calculDistantaTotala()
	{
		return -1.0;
	}

	static short ceaMaiLungaLinie(BaseClass* linii, int nr)
	{
		return -1;
	}

	bool operator!()
	{
		return false;
	}

	short operator+(short val)
	{
		return -1;
	}
};
string BaseClass::denumireSocietateTransport = "???";