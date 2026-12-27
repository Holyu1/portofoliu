#include <iostream>
#include <string>
using namespace std;

class TrainRoute
{
private:
	string departure;
	string destination;
	char* trainCode;

public:
	TrainRoute(string departure, string destination, const char* trainCode)
	{
		this->departure = departure;
		this->destination = destination;
		this->trainCode = new char[strlen(trainCode)+1];
		strcpy_s(this->trainCode, strlen(trainCode) + 1, trainCode);
	}

	TrainRoute(const TrainRoute& r)
	{
		this->departure = r.departure;
		this->destination = r.destination;
		if (r.trainCode != nullptr)
		{
			this->trainCode = new char[strlen(r.trainCode) + 1];
			strcpy_s(this->trainCode, strlen(r.trainCode) + 1, r.trainCode);
		}
	}

	virtual ~TrainRoute()
	{
		if (this->trainCode != nullptr)
			delete[]this->trainCode;
	}

	TrainRoute& operator=(const TrainRoute& r)
	{
		if (this != &r)
		{
			this->departure = r.departure;
			this->destination = r.destination;
			if (this->trainCode != nullptr)
				delete[]this->trainCode;
			if (r.trainCode != nullptr)
			{
				this->trainCode = new char[strlen(r.trainCode) + 1];
				strcpy_s(this->trainCode, strlen(r.trainCode) + 1, r.trainCode);
			}
			else
			{
				this->trainCode = nullptr;
			}
		}
		return *this;
	}

	virtual int totalWeight()
	{
		return 100;
	}

	friend ostream& operator<<(ostream& o, TrainRoute& t);
	friend istream& operator>>(istream& i, TrainRoute& t);
};

class FreightTrainRoute : public TrainRoute
{
private:
	int nbOfWagons;
	float* weigthPerWagon;

public:
	
	FreightTrainRoute() : TrainRoute("", "", "Necunoscut")
	{
		nbOfWagons = 0;
		weigthPerWagon = nullptr;
	}

	FreightTrainRoute(string departure, string destination, const char* trainCode) :
		TrainRoute(departure, destination, trainCode)
	{
		this->nbOfWagons = 0;
		this->weigthPerWagon = nullptr;
	}

	FreightTrainRoute(const FreightTrainRoute& r) : TrainRoute(r)
	{
		nbOfWagons = r.nbOfWagons;
		weigthPerWagon = nullptr;

		if (r.nbOfWagons > 0 && r.weigthPerWagon != nullptr)
		{
			weigthPerWagon = new float[nbOfWagons];
			for (int i = 0; i < nbOfWagons; i++)
			{
				weigthPerWagon[i] = r.weigthPerWagon[i];
			}
		}
		else
		{
			nbOfWagons = 0;
			weigthPerWagon = nullptr;
		}
	}

	~FreightTrainRoute() override
	{
		if (weigthPerWagon != nullptr)
			delete[]weigthPerWagon;
	}

	FreightTrainRoute operator=(const FreightTrainRoute& r)
	{
		if (this != &r)
		{
			TrainRoute::operator=(r);

			delete[]weigthPerWagon;
			weigthPerWagon = nullptr;

			nbOfWagons = r.nbOfWagons;

			if (r.nbOfWagons > 0 && r.weigthPerWagon != nullptr)
			{
				weigthPerWagon = new float[nbOfWagons];
				for (int i = 0; i < nbOfWagons; i++)
				{
					weigthPerWagon[i] = r.weigthPerWagon[i];
				}
			}
			else
			{
				nbOfWagons = 0;
				weigthPerWagon = nullptr;
			}
		}
		return *this;
	}

	void setWeigth(int nbOfWagons, float* weightPerWagon)
	{
		delete[]this->weigthPerWagon;
		this->weigthPerWagon = nullptr;
		this->nbOfWagons = nbOfWagons;
		if (nbOfWagons > 0 && weightPerWagon!=nullptr)
		{
			this->weigthPerWagon = new float[nbOfWagons];
			for (int i = 0; i < nbOfWagons; i++)
			{
				this->weigthPerWagon[i] = weightPerWagon[i];
			}
		}
		else
		{
			this->weigthPerWagon = nullptr;
		}
	}

	int totalWeight() override
	{
		float sum = 0;
		for (int i = 0; i < nbOfWagons; i++)
			sum += weigthPerWagon[i];
		return (int)sum;
	}

	friend ostream& operator<<(ostream& o, const FreightTrainRoute& t);
	friend istream& operator>>(istream& i, FreightTrainRoute& t);
};

ostream& operator<<(ostream& o, const FreightTrainRoute& t)
{
	o << (TrainRoute&)t;
	o << "Nb of wagons: " << t.nbOfWagons << endl;
	o << "Weigth per wagon: ";
	if (t.weigthPerWagon != nullptr && t.nbOfWagons != 0)
	{
		for (int i = 0; i < t.nbOfWagons; i++)
			o << (int)t.weigthPerWagon[i] << " ";
	}
	o << endl;
	return o;
}

istream& operator>>(istream& i, FreightTrainRoute& t)
{
	i >> (TrainRoute&)t;
	i >> t.nbOfWagons;
	delete[]t.weigthPerWagon;
	t.weigthPerWagon = nullptr;
	if (t.nbOfWagons > 0)
	{
		t.weigthPerWagon = new float[t.nbOfWagons];
		for (int j = 0; j < t.nbOfWagons; j++)
			i >> t.weigthPerWagon[j];
	}
	return i;
}

ostream& operator<<(ostream& o, TrainRoute& t)
{
	o << "Departure: " << t.departure << endl;
	o << "Destination: " << t.destination << endl;
	o << "Train code: ";
	if (t.trainCode != nullptr)
	{
		o << t.trainCode << endl;
	}
	else
	{
		o << "N/A";
	}
	return o;
}

istream& operator>>(istream& i, TrainRoute& t)
{	
	cout << "Departure: ";
	getline(i, t.departure);
	cout << endl;
	cout << "Destination: ";
	getline(i, t.destination);
	cout << endl;
	cout << "Train code: ";

	string buffer;
	getline(i, buffer);
	if (t.trainCode != nullptr)
	{
		delete[]t.trainCode;
	}
	t.trainCode = new char[buffer.length()+1];
	strcpy_s(t.trainCode, buffer.length() + 1, buffer.c_str());
	return i;
}

//ATENTIE!!!
//* Sunt punctate doar solutiile originale si individuale
//* Orice incercare de frauda va duce la pierderea intregului punctaj de la seminar
//* Signatura functiilor se poate modifica doar pentru a realiza supradefinirea
//* Utilizarea valorilor din teste pentru a obtine rezultate fals pozitive este considerata frauda

//1. Modificati constructorul cu parametri din clasa TrainRoute pentru a initializa
//statia de plecare, statia de sosire si codul trenului

//2. Respectati "regula celor 3" in cadrul clasei TrainRoute

//3. Modificati operatorul de scriere la consola pentru a afisa informatiile despre ruta
//se pot folosi functii friend sau getteri
//afisarea va fi de forma:
//Departure: departure
//Destination: destination
//Train code: trainCode

//Modificati operatorul de citire de la consola pentru a citi informatii despre ruta
//se vor citi in ordine urmatoarele informatii (fiecare pe o linie noua)
//Departure
//Destination
//Train code
//se pot folosi setteri sau functii friend
//operatorul trebuie sa poata citi siruri de caractere ce contin spatii

//4. Modificati constructorul implicit al clasei FreightTrainRoute
//acesta va initializa numarul de vagoane cu 0 si vectorul de greutati cu nullptr
//statia de plecare si destinatia vor fi initializate cu un sir vid
//codul trenului va fi "Necunoscut"

//5. Modificati constructorului cu parametri al clasei FreightTrainRoute
//astfel incat sa initializeze corect statia de plecare, destinatia si codul trenului
//numarul de vagoane si vectorul de greutati vor ramane 0, respectiv nullptr
//clasa TrainCode nu se poate modifica pentru a contine constructor implicit

//6. Modificati metoda setWeigth astfel incat sa se poata modifica
//vectorul de greutati si numarul de vagoane

//7. Aplicati "regula celor 3" si in clasa derivata

//8. Supraincarcati operatorii de citire si afisare pentru clasa derivata
//cel de afisarea arata in plus urmatoarele linii la consola
//Nb of wagons: nbOfWagons
//Weigth per wagon: weigth1 weigth2 etc.
//se va afisa doar partea intreaga a greutatilor (fara zecimale)
//cel de citire va citi in continuare numarul de vagoane de pe o linie noua
//si greutatile separate prin spatii

//9. Supradefiniti metoda totalWeight in clasa FreightTrainRoute
//astfel incat sa returneze greutatea totala a trenului ca intreg
//prin trunchiere (se ignora zecimalele rezultatului final)

//10. Evitati memory leaks generate odata cu virtualizarea

int main()
{
	//Playgroud
	//Testati aici functiile dorite si folositi debugger-ul pentru eventualele probleme
}