#include <string>
using namespace std;
#pragma once

class BaseClass
{
private:
	string titlu;
	int tipFilm = -1;
	int nrActori = -1;
	string* distributie = nullptr;
	static int lungimeMinimaNume;

	BaseClass operator=(BaseClass b)
	{
		return *this;
	}

	int getNrActori()
	{
		return -1;
	}

	string* getDistributie()
	{
		return nullptr;
	}

	void setDistributie(string* nouaDistributie, int noulNumar)
	{

	}

	string tiparireDistributie()
	{
		return "";
	}

	BaseClass& operator+=(string titlu)
	{
		return *this;
	}

	string operator+(string titlu)
	{
		return "";
	}

	static int numarFilmeSf(BaseClass* filme, int nr)
	{
		return -1;
	}
};
int BaseClass::lungimeMinimaNume = -3;