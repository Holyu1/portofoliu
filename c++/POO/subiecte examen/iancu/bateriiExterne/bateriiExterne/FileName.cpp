
#include <iostream>

using namespace std;

template <typename T>
T gasesteMaxim(T a, T b)
{
	if (a > b) return a;
	else return b;
}

class PowerBank {
private:
	double capacitateBaterie;
	int nrIntrari;
	int* ziIntrare = nullptr;
	static string culoare;

public:
	PowerBank()
	{
		capacitateBaterie = 0;
		nrIntrari = 0;
		ziIntrare = nullptr;
	}

	PowerBank(double capacitateBaterie, int nrIntrari, int* ziIntrare)
	{
		this->capacitateBaterie = capacitateBaterie;
		this->nrIntrari = nrIntrari;
		if (nrIntrari > 0 && ziIntrare != nullptr)
		{
			this->ziIntrare = new int[nrIntrari];
			for (int i = 0; i < nrIntrari; i++)
				this->ziIntrare[i] = ziIntrare[i];
		}
		else
		{
			this->ziIntrare = nullptr;
		}
	}

	PowerBank(const PowerBank& b)
	{
		this->capacitateBaterie = b.capacitateBaterie;
		this->nrIntrari = b.nrIntrari;
		if (b.nrIntrari > 0 && b.ziIntrare != nullptr)
		{
			this->ziIntrare = new int[b.nrIntrari];
			for (int i = 0; i < nrIntrari; i++)
				this->ziIntrare[i] = b.ziIntrare[i];
		}
		else
		{
			this->ziIntrare = nullptr;
		}
	}

	PowerBank& operator=(const PowerBank& b)
	{
		if (this != &b)
		{
			this->capacitateBaterie = b.capacitateBaterie;
			this->nrIntrari = b.nrIntrari;
			if (this->ziIntrare != nullptr)
			{
				delete[]this->ziIntrare;
			}
			if (b.nrIntrari > 0 && b.ziIntrare != nullptr)
			{
				this->ziIntrare = new int[b.nrIntrari];
				for (int i = 0; i < nrIntrari; i++)
					this->ziIntrare[i] = b.ziIntrare[i];
			}
			else
			{
				this->ziIntrare = nullptr;
			}
		}
		return *this;
	}

	~PowerBank()
	{
		if (this->ziIntrare != nullptr)
		{
			delete[]this->ziIntrare;
		}
	}

	double getCapacitateBaterie()
	{
		return this->capacitateBaterie;
	}
	void setCapacitateBaterie(double capacitate)
	{
		this->capacitateBaterie = capacitate;
	}

	int getNrIntrari()
	{
		return this->nrIntrari;
	}
	void setNrIntrari(int nr)
	{
		this->nrIntrari = nr;
	}

	int* getZiIntrare(int nrIntrari)
	{
		int* copie = new int[nrIntrari];
		if (nrIntrari != 0 && this->ziIntrare != nullptr)
		{
			for (int i = 0; i < nrIntrari; i++)
				copie[i] = this->ziIntrare[i];
		}
		return copie;
	}
	void setZiIntrare(int nrNou, int* copie)
	{
		if (copie != nullptr && nrNou > 0)
		{
			if (this->ziIntrare != nullptr)
			{
				delete[]this->ziIntrare;
			}
			this->nrIntrari = nrNou;
			this->ziIntrare = new int[nrNou];
			for (int i = 0; i < nrNou; i++)
				this->ziIntrare[i] = copie[i];
		}
	}

	PowerBank& operator+=(float valoare)
	{
		this->capacitateBaterie += valoare;
		return *this;
	}

	PowerBank& operator-=(float valoare)
	{
		this->capacitateBaterie -= valoare;
		if (this->capacitateBaterie < 0)
		{
			this->capacitateBaterie = 0;
		}
		return *this;
	}

	bool operator==(const PowerBank& b)
	{
		if (this->capacitateBaterie != b.capacitateBaterie)
			return false;
		if (this->nrIntrari != b.nrIntrari)
			return false;
		if (this->ziIntrare == nullptr && b.ziIntrare == nullptr) 
			return true;
		if (this->nrIntrari > 0)
		{
			if (this->ziIntrare == nullptr || b.ziIntrare == nullptr) 
				return false;
			for (int i = 0; i < b.nrIntrari; i++)
			{
				if (this->ziIntrare[i] != b.ziIntrare[i])
				{
					return false;
				}
			}
		}
		return true;
	}

	virtual void afisareTip() 
	{ 
		cout << "Acesta este un PowerBank standard." << endl;
	}

	friend ostream& operator<<(ostream& out, const PowerBank& b);
};
string PowerBank::culoare = "verde";

ostream& operator<<(ostream& out, const PowerBank& b)
{
	out << "Capacitate Baterie: " << b.capacitateBaterie << endl;
	out << "Numari Intrari: " << b.nrIntrari << endl;
	out << "Zile Intrari: ";
	if (b.ziIntrare != nullptr && b.nrIntrari>0)
	{
		for (int i = 0; i < b.nrIntrari; i++)
		{
			out << b.ziIntrare[i] << " ";
		}
	}
	return out;
}

class PowerBankSolar : public PowerBank
{
private:
	int timpIncarcare;

public:
	PowerBankSolar() : PowerBank()
	{
		timpIncarcare = 6;
	}

	PowerBankSolar(int timpIncarcare, double capacitateBaterie, int nrIntrari, int* ziIntrare) : PowerBank(capacitateBaterie, nrIntrari, ziIntrare)
	{
		this->timpIncarcare = timpIncarcare;
	}

	int getTimpIncarcare()
	{
		return this->timpIncarcare;
	}

	void setTimpIncarcare(int valoare)
	{
		this->timpIncarcare = valoare;
	}

	void afisareTip() override
	{
		cout << "Acesta este un PowerBank Solar." << endl;
	}
};

int main() 
{
	int zile[4] = {7, 12, 20, 26};
	PowerBank p1(70.14, 4, zile);

	PowerBank p2 = p1;
	PowerBank p3;
	p3 = p2;

	cout << p3 << endl;
	int zileSolar[] = { 1, 2, 3 };
	PowerBankSolar ps1(10, 100.0, 3, zileSolar);
	
	PowerBank* ptr = new PowerBankSolar();
	ptr->afisareTip();
	delete ptr;

	int x = 10, y = 20;
	cout << gasesteMaxim(x, y) << endl;

	double a = 17.2, b = 18.9;
	cout << gasesteMaxim(a, b) << endl;
	return 0;
}