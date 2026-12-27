#include <iostream>
#include "BaseClass.h"
#include <string>
#pragma warning(disable:4996)
using namespace std;

enum TipComanda { toStay = 5, toGo = 10 };

//Puteti ignora derivarea (ajuta doar la testarea automata)
class ComandaCafea : public BaseClass
{
private:
	char* denumireProdus;
	int timpDeAsteptare;
	double pret;
	TipComanda tipComanda = toStay;
	static int timpMaximAsteptare;
public:
	ComandaCafea()
	{
		denumireProdus = new char[strlen("Necunoscut") + 1];
		strcpy_s(denumireProdus, strlen("Necunoscut") + 1, "Necunoscut");
		timpDeAsteptare = 2;
		pret = 0;
		tipComanda = toStay;
	}
	ComandaCafea(const char* denumireProdus, int timpDeAsteptare, double pret, int tipComanda)
	{
		this->denumireProdus = new char[strlen(denumireProdus) + 1];
		strcpy_s(this->denumireProdus, strlen(denumireProdus) + 1, denumireProdus);
		this->timpDeAsteptare = timpDeAsteptare;
		this->pret = pret;
		this->tipComanda = (TipComanda)tipComanda;
	}
	~ComandaCafea()
	{
		delete[] denumireProdus;
		denumireProdus = nullptr;
	}
	//signatura acestui operator se va modifica conform cerintelor
	ComandaCafea& operator=(ComandaCafea& C)
	{
		if (this != &C)
		{
			if (C.denumireProdus == nullptr)
				this->denumireProdus = nullptr;
			else
			{
				delete[] denumireProdus;
				denumireProdus = new char[strlen(C.denumireProdus) + 1];
				strcpy_s(denumireProdus, strlen(C.denumireProdus) + 1, C.denumireProdus);
			}
			timpDeAsteptare = C.timpDeAsteptare;
			pret = C.pret;
			tipComanda = C.tipComanda;
		}
		return *this;
	}
	char* getDenumireProdus()
	{
		return denumireProdus;
	}
	double getPret()
	{
		return pret;
	}
	void setTimpDeAsteptare(int timpDeAsteptare)
	{
		if (timpDeAsteptare > 0 && timpDeAsteptare <= timpMaximAsteptare)
			this->timpDeAsteptare = timpDeAsteptare;
	}
	ComandaCafea (const ComandaCafea& C)
	{
		if (C.denumireProdus != nullptr)
		{
			this->denumireProdus = new char[strlen(C.denumireProdus) + 1];
			strcpy_s(denumireProdus, strlen(C.denumireProdus) + 1, C.denumireProdus);
		}
		else
			this->denumireProdus = nullptr;
		this->timpDeAsteptare = C.timpDeAsteptare;
		this->pret = C.pret;
		this->tipComanda = C.tipComanda;
	}
	int timpAsteptareOptim()
	{
		if (this->tipComanda == toGo)
			return 60 / 100.0 * timpMaximAsteptare;
		return 70 / 100.0 * timpMaximAsteptare;
	}
	static double pretMediuCafea(ComandaCafea* v, int n)
	{
		double s = 0;
		int i;
		for (i = 0; i <= n - 1; i++)
			s = s + v[i].pret;
		return s / n;
	}
	operator string() {
		return (string)denumireProdus;
	}
	bool operator<(const ComandaCafea& C)
	{
		if (pret < C.pret)
			return 1;
		return 0;
	}
};
int ComandaCafea::timpMaximAsteptare = 10;
int main()
{
	//Playgroud
	//Testati aici clasele, metodele, functiile dorite si folositi debugger-ul
	//pentru a rezolva eventualele probleme
}