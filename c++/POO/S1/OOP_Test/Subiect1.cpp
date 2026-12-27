#include <iostream>
#include "BaseClass.h"
using namespace std;

enum TipBautura {ceai = 100, cafea = 200};

//Puteti ignora derivarea (ajuta doar la testarea automata)
class BauturaCalda : public BaseClass
{
private:
	string denumire;
	TipBautura tipBautura = (TipBautura)200;
	int nrIngrediente;
	int* cantitatiIngrediente;
	static string denumireCafenea;
	const int codCasaDeMarcat = 1;
public:
	BauturaCalda(): codCasaDeMarcat(0)
	{
		denumire = "N/A";
		nrIngrediente = 0;
		cantitatiIngrediente = nullptr;
		tipBautura = cafea;
	}

	BauturaCalda(int codCasaDeMarcat, string denumire, string tipBautura): codCasaDeMarcat (codCasaDeMarcat)
	{
		this->denumire = denumire;
		nrIngrediente = 1;
		cantitatiIngrediente = new int[nrIngrediente];
		cantitatiIngrediente[0] = 500;
		if (tipBautura == "ceai")
			this->tipBautura = ceai;
		else if(tipBautura == "cafea")
			this->tipBautura = cafea;
	}
	int getNrIngrediente()
	{
		return nrIngrediente;
	}
	int* getCantitati ()
	{
		int* copie = new int[nrIngrediente];
		for (int i = 0; i <= nrIngrediente - 1; i++)
			copie[i] = cantitatiIngrediente[i];
		return copie;
	}
	//signatura acestui operator se va modifica conform cerintelor
	BauturaCalda& operator=(const BauturaCalda& B)
	{
		if (this != &B)
		{
			denumire = B.denumire;
			tipBautura = B.tipBautura;
			if (B.nrIngrediente > 0 && B.cantitatiIngrediente != nullptr)
			{
				nrIngrediente = B.nrIngrediente;
				delete[] cantitatiIngrediente;
				cantitatiIngrediente = new int[nrIngrediente];
				for (int i = 0; i <= B.nrIngrediente - 1; i++)
					cantitatiIngrediente[i] = B.cantitatiIngrediente[i];
			}
			else {
				cantitatiIngrediente = nullptr;
				nrIngrediente = 0;
			}
		}
		return *this;
	}
	void setCantitati(int* vector, int nrIng)
	{
		if (vector != nullptr && nrIng > 0)
		{
			delete[] cantitatiIngrediente;
			nrIngrediente = nrIng;
			cantitatiIngrediente = new int[nrIng];
			for (int i = 0; i <= nrIngrediente - 1; i++)
				cantitatiIngrediente[i] = vector[i];
		}
	}
	//signatura acestui operator se va modifica conform cerintelor
	BauturaCalda operator--(int)
	{
		BauturaCalda copie = *this;
		int i;
		for (i = 0; i <= nrIngrediente - 1; i++)
			cantitatiIngrediente[i]--;
		return copie;
	}
	BauturaCalda(const BauturaCalda& B): codCasaDeMarcat (B.codCasaDeMarcat)
	{
		denumire = B.denumire;
		tipBautura = B.tipBautura;
		if (B.nrIngrediente > 0 && B.cantitatiIngrediente != nullptr)
		{
			nrIngrediente = B.nrIngrediente;
			cantitatiIngrediente = new int[nrIngrediente];
			for (int i = 0; i <= B.nrIngrediente - 1; i++)
				cantitatiIngrediente[i] = B.cantitatiIngrediente[i];
		}
		else {
			cantitatiIngrediente = nullptr;
			nrIngrediente = 0;
		}
	}
	~BauturaCalda()
	{
		delete[] cantitatiIngrediente;
		cantitatiIngrediente = nullptr;
	}
	float calculPret()
	{
		int s = 0;
		for (int i = 0; i <= nrIngrediente - 1; i++)
			s = s + cantitatiIngrediente[i];
		if (tipBautura == ceai)
			return s / 100.0 * 5;
		if(tipBautura == cafea) return s / 100.0 * 10;
	}
	static string ceaMaiIeftinaBautura(BauturaCalda* vector, int n)
	{
		string denumire=vector[0].denumire; // am presupus ca primul are pretul cel mai mic
		float min = vector[0].calculPret();
		for(int i = 0;i<=n-1;i++)
			if (vector[i].calculPret() < min)
			{
				min = vector[i].calculPret();
				denumire = vector[i].denumire;
			}
		return denumire;
	}

};
string BauturaCalda::denumireCafenea = "10ToGo";
int main()
{
	//Playgroud
	//Testati aici clasele, metodele, functiile dorite si folositi debugger-ul
	//pentru a rezolva eventualele probleme
}