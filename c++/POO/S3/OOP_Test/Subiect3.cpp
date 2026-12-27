#include <iostream>
#include "BaseClass.h"
using namespace std;

enum TipMijlocTransport {autobuz = 10, troleibuz = 20, tramvai = 30};

//Puteti ignora derivarea (ajuta doar la testarea automata)
class LinieMijlocTransport : public BaseClass
{
private:
	short indicativ;
	TipMijlocTransport tipMijlocTransport = autobuz;
	int nrStatii;
	float* distante;
	static string denumireSocietateTransport;
public:
	~LinieMijlocTransport()
	{
		delete[] distante;
		distante = nullptr;
	}
	LinieMijlocTransport()
	{
		indicativ = 0;
		nrStatii = 0;
		distante = nullptr;
		tipMijlocTransport = autobuz;
	}

	LinieMijlocTransport(short indicativ, int nrStatii, float* distante)
	{
		this->indicativ = indicativ;
		this->tipMijlocTransport = autobuz;
		this->distante = new float[nrStatii - 1];
		if (nrStatii <= 0 || distante == nullptr) {
			this->distante = nullptr;
			this->nrStatii = 0;
		}
		else {
			this->nrStatii = nrStatii;
			for (int i = 0; i < nrStatii - 1; i++)
				this->distante[i] = distante[i];
		}
	}
	int getNrStatii()
	{
		return nrStatii;
	}
	float* getDistante()
	{
		float* copie = new float[nrStatii - 1];
		for (int i = 0; i <= nrStatii - 2; i++)
			copie[i] = distante[i];
		return copie;
	}
	void setTipMijlocTransport(string mijloc)
	{
		if (mijloc == "autobuz")
			tipMijlocTransport = autobuz;
		else if (mijloc == "troleibuz")
			tipMijlocTransport = troleibuz;
		else if(mijloc == "tramvai")
			tipMijlocTransport = tramvai;
	}
	LinieMijlocTransport(const LinieMijlocTransport& L)
	{
		indicativ = L.indicativ;
		tipMijlocTransport = L.tipMijlocTransport;
		nrStatii = L.nrStatii;
		if (L.distante == nullptr || L.nrStatii <= 0)
			distante = nullptr;
		else {
			distante = new float[nrStatii - 1];
			for (int i = 0; i < nrStatii - 1; i++)
				distante[i] = L.distante[i];
		}
	}
	LinieMijlocTransport operator= (const LinieMijlocTransport& L)
	{
		if (this != &L)
		{
			indicativ = L.indicativ;
			tipMijlocTransport = L.tipMijlocTransport;
			nrStatii = L.nrStatii;
			if (L.distante == nullptr || L.nrStatii <= 0)
				distante = nullptr;
			else {
				delete[] distante;
				distante = new float[nrStatii - 1];
				for (int i = 0; i < nrStatii - 1; i++)
					distante[i] = L.distante[i];
			}
		}
		return *this;
	}
	double calculDistantaTotala()
	{
		double s = 0;
		if (distante != nullptr && nrStatii > 1)
			for (int i = 0; i <= nrStatii - 2; i++)
				s = s + distante[i];
		return s;
	}
	static short ceaMaiLungaLinie(LinieMijlocTransport* L, int n)
	{
		double MAX = L[0].calculDistantaTotala();
		short ind = L[0].indicativ;
		for(int i = 1;i<n;i++)
			if (L[i].calculDistantaTotala() > MAX)
			{
				MAX = L[i].calculDistantaTotala();
				ind = L[i].indicativ;
			}
		return ind;
	}
	bool operator!()
	{
		if (indicativ >= 50 && indicativ <= 99 && tipMijlocTransport == autobuz)
			return true;
		return false;
	}
	short operator+(short ind)
	{
		return indicativ + ind;
	}
};
string LinieMijlocTransport::denumireSocietateTransport = "STB";
int main()
{
	//Playgroud
	//Testati aici clasele, metodele, functiile dorite si folositi debugger-ul
	//pentru a rezolva eventualele probleme
}