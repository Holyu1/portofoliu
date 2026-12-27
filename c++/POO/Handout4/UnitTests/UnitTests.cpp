#include "CppUnitTest.h"
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <new>
#include <string>

#define private public
#include "../Handout4/Source.cpp"
#undef private

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

namespace UnitTests
{
	namespace Utilitare
	{
		//numarul de zone de memorie alocate cu new[] si inca neeliberate cu delete[]
		int alocariActive = 0;

		bool aproapeEgal(double a, double b)
		{
			return fabs(a - b) < 0.01;
		}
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
			BiletTren b;
			Assert::IsTrue(b.plecare == "Necunoscuta", L"Constructorul nu initializeaza corect plecarea");
			Assert::IsTrue(b.destinatie == "Necunoscuta", L"Constructorul nu initializeaza corect destinatia");
			Assert::IsTrue(b.numarTren == 0, L"Constructorul nu initializeaza corect numarul trenului");
			Assert::IsTrue(Utilitare::aproapeEgal(b.pret, 50), L"Constructorul nu initializeaza corect pretul");
			Assert::IsTrue(b.locuriRezervate == nullptr, L"Constructorul nu initializeaza corect vectorul de locuri");
			Assert::IsTrue(b.nrLocuri == 0, L"Constructorul nu initializeaza corect numarul de locuri");
		}

		TEST_METHOD(_02TestareConstructorCu3Parametri)
		{
			BiletTren b("Bucuresti", "Brasov", 65.5);
			Assert::IsTrue(b.plecare == "Bucuresti", L"Constructorul nu initializeaza corect plecarea");
			Assert::IsTrue(b.destinatie == "Brasov", L"Constructorul nu initializeaza corect destinatia");
			Assert::IsTrue(Utilitare::aproapeEgal(b.pret, 65.5), L"Constructorul nu initializeaza corect pretul");
			Assert::IsTrue(b.numarTren == 0, L"Constructorul nu initializeaza corect numarul trenului");
			Assert::IsTrue(b.locuriRezervate == nullptr, L"Constructorul nu initializeaza corect vectorul de locuri");
			Assert::IsTrue(b.nrLocuri == 0, L"Constructorul nu initializeaza corect numarul de locuri");

			BiletTren c("Iasi", "Cluj-Napoca", -10);
			Assert::IsTrue(Utilitare::aproapeEgal(c.pret, 50), L"Constructorul nu seteaza pretul implicit pentru un pret negativ");

			BiletTren d("Iasi", "Cluj-Napoca", 0);
			Assert::IsTrue(Utilitare::aproapeEgal(d.pret, 50), L"Constructorul nu seteaza pretul implicit pentru un pret egal cu 0");
		}

		TEST_METHOD(_03TestareConstructorCu4Parametri)
		{
			int v[] = { 12, 13, 14 };

			BiletTren a("Timisoara", "Arad", nullptr, 3);
			Assert::IsTrue(a.plecare == "Timisoara", L"Constructorul nu initializeaza corect plecarea");
			Assert::IsTrue(a.destinatie == "Arad", L"Constructorul nu initializeaza corect destinatia");
			Assert::IsTrue(a.numarTren == 0, L"Constructorul nu initializeaza corect numarul trenului");
			Assert::IsTrue(a.locuriRezervate == nullptr, L"Constructorul nu trateaza corect un vector nullptr");
			Assert::IsTrue(a.nrLocuri == 0, L"Constructorul nu trateaza corect un vector nullptr");
			Assert::IsTrue(Utilitare::aproapeEgal(a.pret, 50), L"Constructorul nu seteaza pretul implicit pentru un bilet fara locuri");

			BiletTren b("Timisoara", "Arad", v, -2);
			Assert::IsTrue(b.locuriRezervate == nullptr && b.nrLocuri == 0, L"Constructorul nu trateaza corect un numar negativ de locuri");

			BiletTren c("Timisoara", "Arad", v, 0);
			Assert::IsTrue(c.locuriRezervate == nullptr && c.nrLocuri == 0, L"Constructorul nu trateaza corect 0 locuri");

			BiletTren d("Constanta", "Bucuresti", v, 3);
			Assert::IsTrue(d.plecare == "Constanta", L"Constructorul nu initializeaza corect plecarea");
			Assert::IsTrue(d.destinatie == "Bucuresti", L"Constructorul nu initializeaza corect destinatia");
			Assert::IsTrue(d.numarTren == 0, L"Constructorul nu initializeaza corect numarul trenului");
			Assert::IsTrue(d.nrLocuri == 3, L"Constructorul nu initializeaza corect numarul de locuri");
			Assert::IsTrue(d.locuriRezervate != nullptr, L"Constructorul nu copiaza vectorul de locuri");
			Assert::IsTrue(d.locuriRezervate != v, L"Constructorul realizeaza o copie superficiala a vectorului de locuri");
			Assert::IsTrue(d.locuriRezervate[0] == 12 && d.locuriRezervate[1] == 13 && d.locuriRezervate[2] == 14,
				L"Constructorul nu copiaza corect valorile vectorului de locuri");
			Assert::IsTrue(Utilitare::aproapeEgal(d.pret, 150), L"Constructorul nu calculeaza corect pretul (50 lei / loc)");
		}

		TEST_METHOD(_04TestareDestructor)
		{
			int v[] = { 12, 13, 14 };
			int inainte = Utilitare::alocariActive;

			BiletTren* pb = new BiletTren("Sibiu", "Brasov", v, 3);
			Assert::IsTrue(Utilitare::alocariActive == inainte + 1,
				L"Constructorul cu 4 parametri nu aloca vectorul de locuri cu new[] (rezolvati intai exercitiul 3)");
			delete pb;
			Assert::IsTrue(Utilitare::alocariActive == inainte, L"Destructorul nu sterge zona de memorie alocata dinamic");

			BiletTren* pg = new BiletTren();
			delete pg;
			Assert::IsTrue(Utilitare::alocariActive == inainte, L"Destructorul nu functioneaza corect pentru un bilet fara locuri");
		}

		TEST_METHOD(_05TestareConstructorDeCopiere)
		{
			int v[] = { 21, 22, 23 };

			BiletTren a("Oradea", "Cluj-Napoca", v, 3);
			a.numarTren = 1745;
			a.pret = 99.5;

			BiletTren* pb = new BiletTren(a);
			Assert::IsTrue(pb->locuriRezervate != a.locuriRezervate,
				L"Constructorul de copiere realizeaza o copie superficiala a vectorului de locuri");
			Assert::IsTrue(pb->plecare == a.plecare, L"Constructorul de copiere nu copiaza corect plecarea");
			Assert::IsTrue(pb->destinatie == a.destinatie, L"Constructorul de copiere nu copiaza corect destinatia");
			Assert::IsTrue(pb->numarTren == 1745, L"Constructorul de copiere nu copiaza corect numarul trenului");
			Assert::IsTrue(Utilitare::aproapeEgal(pb->pret, 99.5), L"Constructorul de copiere nu copiaza corect pretul");
			Assert::IsTrue(pb->nrLocuri == 3, L"Constructorul de copiere nu copiaza corect numarul de locuri");
			Assert::IsTrue(pb->locuriRezervate[0] == 21 && pb->locuriRezervate[1] == 22 && pb->locuriRezervate[2] == 23,
				L"Constructorul de copiere nu copiaza corect valorile vectorului de locuri");

			a.locuriRezervate[0] = 77;
			Assert::IsTrue(pb->locuriRezervate[0] == 21, L"Copia este afectata de modificarea obiectului original");
			delete pb;

			BiletTren c;
			BiletTren d = c;
			Assert::IsTrue(d.locuriRezervate == nullptr && d.nrLocuri == 0,
				L"Constructorul de copiere nu functioneaza pentru un bilet fara locuri");

			int inainte = Utilitare::alocariActive;
			{
				BiletTren x("Oradea", "Cluj-Napoca", v, 3);
				BiletTren y = x;
			}
			Assert::IsTrue(Utilitare::alocariActive == inainte, L"Dupa copiere ramane memorie neeliberata");
		}

		TEST_METHOD(_06TestareMetodeDeAccesDestinatie)
		{
			BiletTren b("Bucuresti", "Brasov", 60);
			Assert::IsTrue(b.getDestinatie() == "Brasov", L"Getter-ul nu returneaza valoarea corecta");

			b.setDestinatie("Ab");
			Assert::IsTrue(b.getDestinatie() == "Brasov", L"Setter-ul accepta o destinatie mai scurta de 3 caractere");

			b.setDestinatie("Bucuresti");
			Assert::IsTrue(b.getDestinatie() == "Brasov", L"Setter-ul accepta o destinatie identica cu plecarea");

			b.setDestinatie("Bod");
			Assert::IsTrue(b.getDestinatie() == "Bod", L"Setter-ul nu accepta o destinatie de exact 3 caractere");

			b.setDestinatie("Sibiu");
			Assert::IsTrue(b.getDestinatie() == "Sibiu", L"Setter-ul nu functioneaza corect");
		}

		TEST_METHOD(_07TestareGetterLocuri)
		{
			int v[] = { 31, 32, 33 };

			BiletTren a("Craiova", "Timisoara", v, 3);
			Assert::IsTrue(a.getNrLocuri() == 3, L"Getter-ul pentru numarul de locuri este gresit");

			int inainte = Utilitare::alocariActive;
			int* rezultat = a.getLocuriRezervate();
			Assert::IsTrue(rezultat != nullptr, L"Getter-ul pentru locuri returneaza nullptr pentru un bilet cu locuri");
			Assert::IsTrue(rezultat != a.locuriRezervate, L"Getter-ul pentru locuri returneaza o copie superficiala");
			Assert::IsTrue(Utilitare::alocariActive == inainte + 1, L"Copia returnata nu este alocata cu new[]");
			Assert::IsTrue(rezultat[0] == 31 && rezultat[1] == 32 && rezultat[2] == 33, L"Copia returnata nu este corecta");

			rezultat[0] = 99;
			Assert::IsTrue(a.locuriRezervate[0] == 31, L"Modificarea copiei afecteaza biletul");
			delete[] rezultat;

			BiletTren b("Craiova", "Timisoara", nullptr, 0);
			Assert::IsTrue(b.getNrLocuri() == 0, L"Getter-ul pentru numarul de locuri este gresit");
			Assert::IsTrue(b.getLocuriRezervate() == nullptr, L"Getter-ul pentru locuri nu returneaza nullptr pentru un bilet fara locuri");
		}

		TEST_METHOD(_08TestareSetterLocuri)
		{
			int v[] = { 41, 42, 43 };
			int w[] = { 5, 80 };

			BiletTren a("Suceava", "Iasi", v, 3);
			int inainte = Utilitare::alocariActive;
			a.setLocuriRezervate(w, 2);

			Assert::IsTrue(a.nrLocuri == 2, L"Setter-ul nu modifica numarul de locuri");
			Assert::IsTrue(a.locuriRezervate != nullptr && a.locuriRezervate != w,
				L"Setter-ul pentru locuri realizeaza o copie superficiala");
			Assert::IsTrue(a.locuriRezervate[0] == 5 && a.locuriRezervate[1] == 80, L"Setter-ul nu copiaza corect valorile");
			Assert::IsTrue(Utilitare::aproapeEgal(a.pret, 100), L"Setter-ul nu recalculeaza pretul");
			Assert::IsTrue(Utilitare::alocariActive == inainte, L"Setter-ul nu elibereaza vectorul vechi");

			w[0] = 7;
			Assert::IsTrue(a.locuriRezervate[0] == 5, L"Modificarea vectorului primit afecteaza biletul");

			int invalid1[] = { 10, 81 };
			int invalid2[] = { 0, 15 };
			a.setLocuriRezervate(nullptr, 2);
			a.setLocuriRezervate(v, 0);
			a.setLocuriRezervate(v, -1);
			a.setLocuriRezervate(invalid1, 2);
			a.setLocuriRezervate(invalid2, 2);
			Assert::IsTrue(a.nrLocuri == 2 && a.locuriRezervate[0] == 5 && a.locuriRezervate[1] == 80,
				L"Setter-ul accepta valori invalide");
			Assert::IsTrue(Utilitare::aproapeEgal(a.pret, 100), L"Setter-ul modifica pretul pentru valori invalide");
		}

		TEST_METHOD(_09TestareMetodeAccesNumeCalator)
		{
			BiletTren a;
			a.setNumeCalator("Ion Popescu");

			char* nume = a.getNumeCalator();
			Assert::IsTrue(nume != nullptr, L"Getter-ul returneaza nullptr dupa setarea numelui");
			Assert::IsTrue(strcmp(nume, "Ion Popescu") == 0, L"Setter-ul sau getter-ul nu functioneaza corect");
			Assert::IsTrue(nume != a.adresaInceputNumeCalator(), L"Getter-ul returneaza o copie superficiala");
			delete[] nume;

			char numeNou[] = "Maria Ionescu";
			a.setNumeCalator(numeNou);
			char* adresa = a.adresaInceputNumeCalator();
			Assert::IsTrue(adresa != nullptr && adresa != numeNou, L"Setter-ul realizeaza o copie superficiala");
			Assert::IsTrue(strcmp(adresa, "Maria Ionescu") == 0, L"Setter-ul nu copiaza corect numele");

			numeNou[0] = 'X';
			Assert::IsTrue(strcmp(a.adresaInceputNumeCalator(), "Maria Ionescu") == 0, L"Modificarea sirului primit afecteaza biletul");

			a.setNumeCalator("Al");
			Assert::IsTrue(strcmp(a.adresaInceputNumeCalator(), "Maria Ionescu") == 0, L"Setter-ul accepta un nume mai scurt de 3 caractere");

			a.setNumeCalator(nullptr);
			Assert::IsTrue(strcmp(a.adresaInceputNumeCalator(), "Maria Ionescu") == 0, L"Setter-ul nu trateaza corect valoarea nullptr");
		}

		TEST_METHOD(_10TestareGestionareCampNou)
		{
			int v[] = { 1, 2 };

			BiletTren a;
			BiletTren b("Bucuresti", "Constanta", 80);
			BiletTren c("Bucuresti", "Constanta", v, 2);
			Assert::IsTrue(a.adresaInceputNumeCalator() == nullptr && b.adresaInceputNumeCalator() == nullptr
				&& c.adresaInceputNumeCalator() == nullptr, L"Constructorii nu initializeaza numele cu nullptr");
			Assert::IsTrue(a.getNumeCalator() == nullptr, L"Getter-ul nu returneaza nullptr pentru un bilet fara nume");

			a.setNumeCalator("Andrei Pop");
			Assert::IsTrue(a.adresaInceputNumeCalator() != nullptr, L"Setter-ul pentru nume nu functioneaza (rezolvati intai exercitiul 9)");

			BiletTren* pb = new BiletTren(a);
			Assert::IsTrue(pb->adresaInceputNumeCalator() != nullptr, L"Constructorul de copiere nu copiaza numele");
			Assert::IsTrue(pb->adresaInceputNumeCalator() != a.adresaInceputNumeCalator(),
				L"Constructorul de copiere realizeaza o copie superficiala a numelui");
			Assert::IsTrue(strcmp(pb->adresaInceputNumeCalator(), "Andrei Pop") == 0, L"Constructorul de copiere nu copiaza corect numele");
			delete pb;

			BiletTren d;
			BiletTren e = d;
			Assert::IsTrue(e.adresaInceputNumeCalator() == nullptr, L"Constructorul de copiere nu functioneaza pentru un bilet fara nume");

			int inainte = Utilitare::alocariActive;
			{
				BiletTren x;
				x.setNumeCalator("Ion Popescu");
				x.setNumeCalator("Maria Ionescu");
				Assert::IsTrue(Utilitare::alocariActive == inainte + 1, L"Setter-ul nu elibereaza numele vechi");
			}
			Assert::IsTrue(Utilitare::alocariActive == inainte, L"Destructorul nu elibereaza memoria ocupata de nume");
		}
	};
}