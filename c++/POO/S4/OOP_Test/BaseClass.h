#include <string>
using namespace std;
#pragma once

class BaseClass
{
private:
	char* titular = nullptr;
	bool validat = true; //Valoare opusa celei default cerute
	double pret = -50;
	int tipBilet = -1;
	const int serieUnica = -1;


	BaseClass operator=(BaseClass b)
	{
		return *this;
	}

	char* getTitular()
	{
		return nullptr;
	}

	int getSerieUnica()
	{
		return 0;
	}

	void setValidat(bool val)
	{

	}

	bool controlBilet()
	{
		return true; //Valoare opusa
	}

	static int numarContravenienti(BaseClass* bilete, int nr)
	{
		return 0;
	}

	bool operator!()
	{
		return false;
	}

	bool operator==(BaseClass b)
	{
		return false;
	}
};