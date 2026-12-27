#include <string>
using namespace std;
#pragma once

class BaseClass
{
private:
	string denumire;
	int nrIngrediente = -5;
	int* cantitatiIngrediente = nullptr;
	int tipBautura = -1;
	static string denumireCafenea;
	const int codCasaDeMarcat = -1;

	int getNrIngrediente()
	{
		return -1;
	}

	int* getCantitati()
	{
		return nullptr;
	}

	void setCantitati(int* valori, int nr)
	{

	}

	float calculPret()
	{
		return -1;
	}

	explicit operator float()
	{
		return -1.0f;
	}

	static string ceaMaiIeftinaBautura(BaseClass* conturi, int nr)
	{
		return "";
	}
};
string BaseClass::denumireCafenea = "???";