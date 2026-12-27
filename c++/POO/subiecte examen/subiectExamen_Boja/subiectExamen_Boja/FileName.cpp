#include <iostream>
#include <string>

using namespace std;

class Locuinta
{
private:
	char* numeClient = nullptr;
	int suprafataUtila;
	float discount;

public:
	Locuinta()
	{
		this->numeClient = nullptr;
		this->suprafataUtila = 0;
		this->discount = 0;
	}
	Locuinta(const char* numeClient, int suprafataUtila, float discount)
	{
		this->numeClient = new char[strlen(numeClient) + 1];
		strcpy_s(this->numeClient, strlen(numeClient) + 1, numeClient);
		this->suprafataUtila = suprafataUtila;
		this->discount = discount;
	}
	Locuinta(const Locuinta& l)
	{
		this->numeClient = new char[strlen(l.numeClient) + 1];
		strcpy_s(this->numeClient, strlen(l.numeClient) + 1, l.numeClient);
		this->suprafataUtila = l.suprafataUtila;
		this->discount = l.discount;
	}
	virtual ~Locuinta()
	{
		if (this->numeClient != nullptr)
		{
			delete[]this->numeClient;
		}
	}
	Locuinta& operator=(const Locuinta& l)
	{
		if (this != &l)
		{
			if (this->numeClient != nullptr)
			{
				delete[]this->numeClient;
			}
			this->numeClient = new char[strlen(l.numeClient) + 1];
			strcpy_s(this->numeClient, strlen(l.numeClient) + 1, l.numeClient);
			this->suprafataUtila = l.suprafataUtila;
			this->discount = l.discount;
		}
		return *this;
	}
	Locuinta& operator++()
	{
		if (this->discount < 10)
		{
			this->discount++;
		}
		return *this;
	}
	Locuinta operator++(int)
	{
		Locuinta copie = *this;
		if (this->discount < 10)
		{

			this->discount++;
		}
		return copie;
	}
	Locuinta& operator--()
	{
		if (this->discount > 0)
		{
			this->discount--;
		}
		return *this;
	}
	Locuinta operator--(int)
	{
		Locuinta copie = *this;
		if (this->discount > 0)
		{

			this->discount--;
		}
		return copie;
	}
	operator int()
	{
		return this->suprafataUtila;
	}
	void setNumeClient(const char* nume) 
	{
		if(numeClient!=nullptr)
		{
			delete[] numeClient;
		}
		if (nume) 
		{
			numeClient = new char[strlen(nume) + 1];
			strcpy_s(numeClient, strlen(nume) + 1, nume);
		}
		else 
		{
			numeClient = nullptr;
		}
	}
	friend istream& operator>>(istream& f, Locuinta& l);
};
istream& operator>>(istream& in, Locuinta& l)
{
	cout << "Nume client: ";
	string buffer;
	in >> buffer;
	if (l.numeClient != nullptr)
	{
		delete[]l.numeClient;
	}
	l.numeClient = new char[buffer.length() + 1];
	strcpy_s(l.numeClient, buffer.length() + 1, buffer.c_str());
	cout << "Suprafata utila: ";
	in >> l.suprafataUtila;
	cout << "Discount: ";
	in >> l.discount;
	return in;
}

class Apartament : public Locuinta
{
private:
	int etaj;
public:
	Apartament() : Locuinta()
	{
		etaj = 0;
	}
	Apartament(int etaj, const char* numeClient, int suprafataUtila, float discount) : Locuinta(numeClient, suprafataUtila, discount)
	{
		this->etaj = etaj;
	}
	friend istream& operator>>(istream& in, Apartament& a);
};
istream& operator>>(istream& in, Apartament& a)
{
	in >> (Locuinta&)(a);
	in >> a.etaj;
	return in;
}

class Casa : public Locuinta
{
private:
	int suprafataCurte;
	int nrEtaje;
	float* suprafataEtaje = nullptr;
public:
	Casa() : Locuinta()
	{
		this->suprafataCurte = 0;
		this->nrEtaje = 0;
		this->suprafataEtaje = nullptr;
	}
	Casa(int suprafataCurte, int nrEtaje, float* suprafataEtaje, const char* numeClient, int suprafataUtila, float discount) : Locuinta(numeClient, suprafataUtila, discount)
	{
		this->suprafataCurte = suprafataCurte;
		this->nrEtaje = nrEtaje;
		if (nrEtaje > 0 && suprafataEtaje != nullptr)
		{
			this->suprafataEtaje = new float[nrEtaje];
			for (int i = 0; i < nrEtaje; i++)
			{
				this->suprafataEtaje[i] = suprafataEtaje[i];
			}
		}
	}
	Casa(const Casa& c) : Locuinta(c)
	{
		this->suprafataCurte = c.suprafataCurte;
		this->nrEtaje = c.nrEtaje;
		if (c.nrEtaje > 0 && c.suprafataEtaje != nullptr)
		{
			this->suprafataEtaje = new float[c.nrEtaje];
			for (int i = 0; i < c.nrEtaje; i++)
			{
				this->suprafataEtaje[i] = c.suprafataEtaje[i];
			}
		}
	}
	~Casa()
	{
		if (this->suprafataEtaje != nullptr)
		{
			delete[]this->suprafataEtaje;
		}
	}
	Casa& operator=(const Casa& c)
	{
		if (this != &c)
		{
			Locuinta::operator=(c);
			this->suprafataCurte = c.suprafataCurte;
			this->nrEtaje = c.nrEtaje;
			if (this->suprafataEtaje != nullptr)
			{
				delete[]this->suprafataEtaje;
			}
			if (c.nrEtaje > 0 && c.suprafataEtaje != nullptr)
			{
				if (this->suprafataEtaje != nullptr)
				{
					delete[]this->suprafataEtaje;
				}
				this->suprafataEtaje = new float[c.nrEtaje];
				for (int i = 0; i < c.nrEtaje; i++)
				{
					this->suprafataEtaje[i] = c.suprafataEtaje[i];
				}
			}
		}
		return *this;
	}
	friend istream& operator>>(istream& in, Casa& c);
};
istream& operator>>(istream& in, Casa& c)
{
	in >> (Locuinta&)(c);
	cout << "Suprafata curte:";
	in >> c.suprafataCurte;
	cout << "Nr etaje:";
	in >> c.nrEtaje;
	cout << "Suprafata etaje:";
	if (c.suprafataEtaje != nullptr)
	{
		delete[]c.suprafataEtaje;
	}
	if (c.nrEtaje > 0)
	{
		c.suprafataEtaje = new float[c.nrEtaje];
		for (int i = 0; i < c.nrEtaje; i++)
		{
			in >> c.suprafataEtaje[i];
		}
	}
	return in;
}

int main()
{
	Locuinta l1;
	Locuinta l2("Ionel", 100, 4);
	Locuinta l3 = l2;
	l1 = l3;
	l1++;
	l3--;

	Apartament a;

	float suprafete[2] = { 60.5f, 55.0f };
	Casa c1;
	Casa c2(15, 2, suprafete, "Ionel", 100, 4.0f);

}