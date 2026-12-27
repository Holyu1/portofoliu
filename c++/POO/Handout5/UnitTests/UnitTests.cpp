#include "CppUnitTest.h"
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <new>
#include <string>

#define private public
#include "../Handout5/Source.cpp"
#undef private

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

namespace UnitTests
{
	namespace Utilitare
	{
		int alocariActive = 0;
	}
}

void* operator new[](size_t dimensiune)
{
	void* p = malloc(dimensiune > 0 ? dimensiune : 1);
	if (p == nullptr)
	{
		throw std::bad_alloc();
	}
	UnitTests::Utilitare::alocariActive++;
	return p;
}

void operator delete[](void* p) noexcept
{
	if (p != nullptr)
	{
		UnitTests::Utilitare::alocariActive--;
		free(p);
	}
}

void operator delete[](void* p, size_t) noexcept
{
	operator delete[](p);
}

namespace UnitTests
{
	TEST_CLASS(TesteUnitare)
	{
	public:

		TEST_METHOD(_01TestareConstructorImplicit)
		{
			int inainte = Utilitare::alocariActive;
			BicicletaElectrica* pb = new BicicletaElectrica();
			Assert::IsTrue(pb->numarCadru == 1, L"Constructorul nu initializeaza corect numarul de cadru");
			Assert::IsTrue(pb->producator != nullptr, L"Constructorul nu initializeaza producatorul");
			Assert::IsTrue(strcmp(pb->producator, "Necunoscut") == 0, L"Constructorul nu initializeaza corect producatorul");
			Assert::IsTrue(Utilitare::alocariActive == inainte + 1, L"Producatorul nu este alocat dinamic cu new[]");
			Assert::IsTrue(pb->kmParcursi == 0, L"Constructorul nu initializeaza corect numarul de km parcursi");
			delete pb;
		}

		TEST_METHOD(_02TestareConstructorCu3Parametri)
		{
			char producator[] = "Cube";
			BicicletaElectrica x(12345, producator, 250);
			Assert::IsTrue(x.numarCadru == 12345, L"Constructorul nu initializeaza corect numarul de cadru");
			Assert::IsTrue(x.producator != nullptr && strcmp(x.producator, "Cube") == 0, L"Constructorul nu initializeaza corect producatorul");
			Assert::IsTrue(x.producator != producator, L"Constructorul realizeaza o copie superficiala a producatorului");
			Assert::IsTrue(x.kmParcursi == 250, L"Constructorul nu initializeaza corect numarul de km parcursi");

			producator[0] = 'X';
			Assert::IsTrue(strcmp(x.producator, "Cube") == 0, L"Modificarea sirului primit afecteaza bicicleta");

			BicicletaElectrica y(7, nullptr, -30);
			Assert::IsTrue(y.producator != nullptr && strcmp(y.producator, "Necunoscut") == 0,
				L"Constructorul nu foloseste \"Necunoscut\" pentru un producator nullptr");
			Assert::IsTrue(y.kmParcursi == 0, L"Constructorul nu seteaza 0 km pentru o valoare negativa");

			BicicletaElectrica z(8, "", 10);
			Assert::IsTrue(z.producator != nullptr && strcmp(z.producator, "Necunoscut") == 0,
				L"Constructorul nu foloseste \"Necunoscut\" pentru un producator vid");
		}

		TEST_METHOD(_03TestareDestructor)
		{
			int inainte = Utilitare::alocariActive;

			BicicletaElectrica* pb = new BicicletaElectrica(456, "Giant", 1200);
			Assert::IsTrue(Utilitare::alocariActive == inainte + 1,
				L"Constructorul cu 3 parametri nu aloca producatorul cu new[] (rezolvati intai exercitiul 2)");
			delete pb;
			Assert::IsTrue(Utilitare::alocariActive == inainte, L"Destructorul nu sterge zona de memorie alocata dinamic");

			BicicletaElectrica* pi = new BicicletaElectrica();
			delete pi;
			Assert::IsTrue(Utilitare::alocariActive == inainte, L"Destructorul nu elibereaza memoria pentru o bicicleta creata cu constructorul implicit");
		}

		TEST_METHOD(_04TestareConstructorDeCopiere)
		{
			BicicletaElectrica x(45678, "Trek", 150);

			BicicletaElectrica* py = new BicicletaElectrica(x);
			Assert::IsTrue(py->producator != x.producator, L"Constructorul de copiere realizeaza o copie superficiala a producatorului");
			Assert::IsTrue(py->numarCadru == 45678, L"Constructorul de copiere nu copiaza numarul de cadru");
			Assert::IsTrue(py->kmParcursi == 150, L"Constructorul de copiere nu copiaza numarul de km parcursi");
			Assert::IsTrue(py->producator != nullptr && strcmp(py->producator, "Trek") == 0, L"Constructorul de copiere nu copiaza corect producatorul");

			x.producator[0] = 'X';
			Assert::IsTrue(strcmp(py->producator, "Trek") == 0, L"Copia este afectata de modificarea obiectului original");
			delete py;

			int inainte = Utilitare::alocariActive;
			{
				BicicletaElectrica a(1, "Trek", 10);
				BicicletaElectrica b = a;
			}
			Assert::IsTrue(Utilitare::alocariActive == inainte, L"Dupa copiere ramane memorie neeliberata");
		}

		TEST_METHOD(_05TestareOperatorAtribuire)
		{
			int inainte = Utilitare::alocariActive;

			BicicletaElectrica* px = new BicicletaElectrica(45678, "Cube", 1500);
			BicicletaElectrica* py = new BicicletaElectrica(12345, "Giant", 1200);
			BicicletaElectrica* pz = new BicicletaElectrica();

			*pz = *py = *px;
			Assert::IsTrue(py->producator != px->producator && pz->producator != px->producator && pz->producator != py->producator,
				L"Operatorul = realizeaza o copie superficiala a producatorului");
			Assert::IsTrue(py->producator != nullptr && strcmp(py->producator, "Cube") == 0, L"Operatorul = nu copiaza corect producatorul");
			Assert::IsTrue(pz->producator != nullptr && strcmp(pz->producator, "Cube") == 0, L"Operatorul = nu functioneaza in cascada");
			Assert::IsTrue(py->kmParcursi == 1500 && pz->kmParcursi == 1500, L"Operatorul = nu copiaza corect numarul de km parcursi");
			Assert::IsTrue(py->numarCadru == 12345 && pz->numarCadru == 1, L"Operatorul = nu trebuie sa modifice numarul de cadru");
			Assert::IsTrue(Utilitare::alocariActive == inainte + 3, L"Operatorul = nu elibereaza memoria veche");

			*px = *px;
			Assert::IsTrue(px->producator != nullptr && strcmp(px->producator, "Cube") == 0 && px->kmParcursi == 1500,
				L"Operatorul = nu functioneaza corect la auto-atribuire");

			delete px;
			delete py;
			delete pz;
			Assert::IsTrue(Utilitare::alocariActive == inainte, L"Dupa atribuire ramane memorie neeliberata");
		}

		TEST_METHOD(_06TestareAtributStatic)
		{
			Assert::IsTrue(BicicletaElectrica::tipBicicleta == "Urbana", L"Campul static nu este initializat corect");
		}

		TEST_METHOD(_07TestareMetodeAccesStatice)
		{
			struct RestaurareTip
			{
				string valoareInitiala = BicicletaElectrica::tipBicicleta;
				~RestaurareTip() { BicicletaElectrica::tipBicicleta = valoareInitiala; }
			} restaurare;

			BicicletaElectrica::tipBicicleta = "Pliabila";
			Assert::IsTrue(BicicletaElectrica::getTipBicicleta() == "Pliabila", L"Getter-ul pentru campul static nu returneaza corect valoarea");

			BicicletaElectrica::setTipBicicleta("MTB");
			Assert::IsTrue(BicicletaElectrica::tipBicicleta == "MTB", L"Setter-ul pentru campul static nu seteaza corect valoarea");

			BicicletaElectrica::setTipBicicleta("Urbana");
			Assert::IsTrue(BicicletaElectrica::tipBicicleta == "Urbana", L"Setter-ul pentru campul static nu accepta valoarea Urbana");

			BicicletaElectrica::setTipBicicleta("Cursiera");
			Assert::IsTrue(BicicletaElectrica::tipBicicleta == "Urbana", L"Setter-ul pentru campul static accepta o valoare nepermisa");

			BicicletaElectrica::setTipBicicleta("mtb");
			Assert::IsTrue(BicicletaElectrica::tipBicicleta == "Urbana", L"Setter-ul pentru campul static accepta o valoare nepermisa");
		}

		TEST_METHOD(_08TestareMetodaStaticaDeCalcul)
		{
			long rezultat = BicicletaElectrica::getTotalKmPerProducator(nullptr, 0, nullptr);
			Assert::IsTrue(rezultat == 0, L"Metoda statica nu valideaza vectorul primit ca parametru");

			BicicletaElectrica v[] = {
				BicicletaElectrica(1, "Cube", 120),
				BicicletaElectrica(2, "Giant", 250),
				BicicletaElectrica(3, "CUBE", 240),
				BicicletaElectrica(4, "Giant", 190),
				BicicletaElectrica(5, "Trek", 100)
			};

			rezultat = BicicletaElectrica::getTotalKmPerProducator(v, 5, "Cube");
 			Assert::IsTrue(rezultat == 360, L"Metoda statica nu returneaza rezultatul corect (atentie la litere mari / mici)");
			rezultat = BicicletaElectrica::getTotalKmPerProducator(v, 5, "giant");
			Assert::IsTrue(rezultat == 440, L"Metoda statica nu returneaza rezultatul corect (atentie la litere mari / mici)");
			rezultat = BicicletaElectrica::getTotalKmPerProducator(v, 5, "Trek");
			Assert::IsTrue(rezultat == 100, L"Metoda statica nu ia in calcul ultima bicicleta din vector");
			rezultat = BicicletaElectrica::getTotalKmPerProducator(v, 5, "Cub");
			Assert::IsTrue(rezultat == 0, L"Metoda statica nu compara corect numele producatorilor");
			rezultat = BicicletaElectrica::getTotalKmPerProducator(v, 5, "Cubes");
			Assert::IsTrue(rezultat == 0, L"Metoda statica nu compara corect numele producatorilor");
			rezultat = BicicletaElectrica::getTotalKmPerProducator(v, 0, "Cube");
			Assert::IsTrue(rezultat == 0, L"Metoda statica nu valideaza numarul de elemente");
			rezultat = BicicletaElectrica::getTotalKmPerProducator(v, 5, nullptr);
			Assert::IsTrue(rezultat == 0, L"Metoda statica nu valideaza producatorul primit ca parametru");
		}

		TEST_METHOD(_09TestareRelatieCompunere)
		{
			BicicletaElectrica x(10, "Cube", 20);
			Acumulator initial = x.getAcumulator();
			Assert::IsTrue(initial.getProducator() == "Necunoscut" && initial.getAutonomieKm() == 0,
				L"Bicicleta nu are un acumulator implicit");

			x.setAcumulator(Acumulator("Bosch", 80));
			Acumulator a = x.getAcumulator();
			Assert::IsTrue(a.getProducator() == "Bosch", L"Metodele setAcumulator / getAcumulator nu functioneaza corect");
			Assert::IsTrue(a.getAutonomieKm() == 80, L"Metodele setAcumulator / getAcumulator nu functioneaza corect");

			x.setAcumulator(Acumulator("Shimano", 0));
			x.setAcumulator(Acumulator("Yamaha", -50));
			a = x.getAcumulator();
			Assert::IsTrue(a.getProducator() == "Bosch" && a.getAutonomieKm() == 80,
				L"Metoda setAcumulator accepta un acumulator fara autonomie");

			BicicletaElectrica* pc = new BicicletaElectrica(x);
			Assert::IsTrue(pc->producator != x.producator, L"Constructorul de copiere realizeaza o copie superficiala (rezolvati intai exercitiul 4)");
			Assert::IsTrue(pc->getAcumulator().getProducator() == "Bosch" && pc->getAcumulator().getAutonomieKm() == 80,
				L"Constructorul de copiere nu copiaza acumulatorul");
			delete pc;

			BicicletaElectrica* pd = new BicicletaElectrica();
			*pd = x;
			Assert::IsTrue(pd->producator != x.producator, L"Operatorul = realizeaza o copie superficiala (rezolvati intai exercitiul 5)");
			Assert::IsTrue(pd->getAcumulator().getProducator() == "Bosch" && pd->getAcumulator().getAutonomieKm() == 80,
				L"Operatorul = nu copiaza acumulatorul");
			delete pd;
		}

		TEST_METHOD(_10TestareGetKmRamasi)
		{
			Acumulator a("Bosch", 80);

			BicicletaElectrica x(123, "Giant", 30);
			x.setAcumulator(a);
			Assert::IsTrue(x.getKmRamasi() == 45, L"Metoda getKmRamasi nu returneaza valoarea corecta (atentie la rezerva de 5 km)");

			BicicletaElectrica y(456, "Trek", 75);
			y.setAcumulator(a);
			Assert::IsTrue(y.getKmRamasi() == 0, L"Metoda getKmRamasi nu returneaza 0 cand se atinge rezerva de siguranta");

			BicicletaElectrica z(789, "Cube", 78);
			z.setAcumulator(a);
			Assert::IsTrue(z.getKmRamasi() == 0, L"Metoda getKmRamasi returneaza o valoare negativa");

			BicicletaElectrica w(321, "Cube", 0);
			Assert::IsTrue(w.getKmRamasi() == 0, L"Metoda getKmRamasi nu returneaza 0 pentru o bicicleta fara acumulator");
		}
	};
}