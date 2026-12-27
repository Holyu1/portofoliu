#include <string>
using namespace std;
#pragma once

class BaseClass
{
private:
	char* denumireProdus = nullptr;
	int timpDeAsteptare = -5;
	double pret = -50;
	int tipComanda = -1;
	static int timpMaximAsteptare;


	BaseClass operator=(BaseClass b)
	{
		return *this;
	}

	string getDenumireProdus()
	{
		return "";
	}

	double getPret()
	{
		return 0;
	}

	void setTimpDeAsteptare(int val)
	{

	}

	int timpAsteptareOptim()
	{
		return 0;
	}

	static double pretMediuCafea(BaseClass* comenzi, int nr)
	{
		return 0;
	}

	explicit operator string()
	{
		return "";
	}

	int operator<(BaseClass b)
	{
		return 0;
	}
};
int BaseClass::timpMaximAsteptare = -75;