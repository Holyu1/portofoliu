#include <iostream>
#include "BaseClass.h"
#include <string>
#pragma warning(disable:4996)
using namespace std;

enum TipBilet { unaCalatorie = 1, abonamentLunar = 10, abonamentAnual = 100};

//Puteti ignora derivarea (ajuta doar la testarea automata)
class BiletTransportComun : public BaseClass
{
private:
	char* titular;
	bool validat;
	double pret;
	TipBilet tipBilet = unaCalatorie;
	const int serieUnica = 1;
public:

	BiletTransportComun()
	{
		titular = new char[strlen("Anonim") + 1];
		strcpy_s(titular, strlen("Anonim") + 1, "Anonim");
		validat = false;
		pret = 0;
		tipBilet = unaCalatorie;
	}

	BiletTransportComun(const char* titular, bool validat, double pret, int tipBilet)
	{
		if (titular == nullptr)
			this->titular = nullptr;
		else
		{
			this->titular = new char[strlen(titular) + 1];
			strcpy_s(this->titular, strlen(titular) + 1, titular);
		}
		this->validat = validat;
		this->pret = pret;
		this->tipBilet = (TipBilet)tipBilet;
	}
	char* getTitular()
	{
		if (titular == nullptr)
			return nullptr;
		else
		{
			char* copie = new char[strlen(titular) + 1];
			strcpy_s(copie, strlen(titular) + 1, titular);
			return copie;
		}
	}
	const int getSerieUnica()
	{
		return serieUnica;
	}
	void setValidat(bool validat)
	{
		this->validat = validat;
	}
	BiletTransportComun(const BiletTransportComun& B): serieUnica(B.serieUnica)
	{
		if (B.titular == nullptr)
			titular = nullptr;
		else
		{
			titular = new char[strlen(B.titular) + 1];
			strcpy_s(titular, strlen(B.titular) + 1, B.titular);
		}
		validat = B.validat;
		pret = B.pret;
		tipBilet = B.tipBilet;
	}
	~BiletTransportComun()
	{
		delete[] titular;
		titular = nullptr;
	}
	//signatura acestui operator se va modifica conform cerintelor
	BiletTransportComun operator=(const BiletTransportComun& B)
	{
		if (this != &B)
		{
			if (B.titular == nullptr)
				titular = nullptr;
			else
			{
				delete[] titular;
				titular = new char[strlen(B.titular) + 1];
				strcpy_s(titular, strlen(B.titular) + 1, B.titular);
			}
			validat = B.validat;
			pret = B.pret;
			tipBilet = B.tipBilet;
		}
		return *this;
	}
	bool controlBilet()
	{
		if (tipBilet == unaCalatorie)
			if (validat == true)
				return true;
			else
				return false;
		else
			return true;
	}
	static int numarContravenienti(BiletTransportComun* B, int n)
	{
		int k = 0;
		for (int i = 0; i < n; i++)
			if (B[i].controlBilet() == false)
				k++;
		return k;
	}
	bool operator!()
	{
		if (validat == true)
			return true;
		return false;
	}
	bool operator==(BiletTransportComun& B)
	{
		if (strcmp(titular,B.titular)!=0)
			return false;
		if (validat != B.validat)
			return false;
		if (pret != B.pret)
			return false;
		if (tipBilet != B.tipBilet)
			return false;
		return true;
	}
};

int main()
{
	//Playgroud
	//Testati aici clasele, metodele, functiile dorite si folositi debugger-ul
	//pentru a rezolva eventualele probleme
}