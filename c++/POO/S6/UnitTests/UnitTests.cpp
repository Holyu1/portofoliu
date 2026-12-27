#include "CppUnitTest.h"
#include <string>
#include <stdexcept>
#define private public
#include "..//OOP_Test/Subiect6.cpp" 
#undef private

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

namespace UnitTests
{
	int GetTipFilmValue(string tip)
	{
		if (tip == "actiune") return 1;
		if (tip == "comedie") return 2;
		if (tip == "sf") return 3;
		if (tip == "drama") return 4;
		return 1; // Default actiune
	}

	TEST_CLASS(TesteUnitare)
	{
	public:

		TEST_METHOD(testA_05puncte)
		{
			Film f;

			f.BaseClass::titlu = "Alt titlu";
			f.titlu = "Dune";
			Assert::AreNotEqual(f.BaseClass::titlu, f.titlu,
				L"Campul titlu nu este corect definit");

			f.BaseClass::tipFilm = -5;
			Assert::AreNotEqual(f.BaseClass::tipFilm, (int)f.tipFilm,
				L"Campul tipFilm nu este corect definit");
			Assert::AreEqual((int)f.tipFilm, 1, // 1 = actiune (default)
				L"Campul tipFilm nu este corect initializat");

			f.BaseClass::nrActori = 5;
			f.nrActori = 7;
			Assert::AreNotEqual(f.BaseClass::nrActori, f.nrActori,
				L"Campul nrActori nu este corect definit");

			f.BaseClass::distributie = new string[1];
			f.distributie = nullptr;
			Assert::AreNotEqual((void*)f.BaseClass::distributie, (void*)f.distributie,
				L"Campul distributie nu este corect definit");
			delete[] f.BaseClass::distributie;
		}

		TEST_METHOD(testB_05puncte)
		{
			Film f;
			Assert::AreEqual(Film::lungimeMinimaNume, 3,
				L"Campul static lungimeMinimaNume nu este corect definit/initializat (3)");
		}

		TEST_METHOD(testC_05puncte)
		{
			Film f;
			Assert::AreEqual(f.titlu, (string)"TBD",
				L"Constructorul default nu initializeaza titlu cu 'TBD'");
			Assert::AreEqual(f.nrActori, 0,
				L"Constructorul default nu initializeaza nrActori cu 0");
			Assert::IsNull(f.distributie,
				L"Constructorul default nu initializeaza distributie cu nullptr");
			Assert::AreEqual((int)f.tipFilm, 1, // actiune
				L"Constructorul default nu initializeaza tipFilm cu actiune");
		}

		TEST_METHOD(testD_05puncte)
		{
			Film f("Titanic", "drama");
			int tipDrama = GetTipFilmValue("drama");

			Assert::AreEqual(f.titlu, (string)"Titanic",
				L"Constructorul cu parametri nu initializeaza titlu cu valoarea specificata");
			Assert::AreEqual(f.nrActori, 1,
				L"Constructorul cu parametri nu initializeaza nrActori cu 1");

			Assert::IsNotNull(f.distributie,
				L"Constructorul cu parametri nu initializeaza distributie");
			Assert::AreEqual(f.distributie[0], string("Anonim"),
				L"Constructorul cu parametri nu initializeaza distributie cu 'Anonim'");

			Assert::AreEqual((int)f.tipFilm, tipDrama,
				L"Constructorul cu parametri nu initializeaza tipFilm pe baza stringului");

			Film f2("Star Wars", "sf");
			int tipSf = GetTipFilmValue("sf");
			Assert::AreEqual((int)f2.tipFilm, tipSf,
				L"Constructorul cu parametri nu initializeaza tipFilm cu sf");
		}

		TEST_METHOD(testE_05puncte)
		{
			Film f("Test", "actiune");
			f.distributie = new string[2]{ "A", "B" };
			f.nrActori = 2;

			int val = f.getNrActori();
			Assert::AreEqual(val, 2,
				L"getNrActori nu functioneaza corect");

			string* v = f.getDistributie();
			Assert::IsFalse(v == f.distributie,
				L"getDistributie realizeaza un shallow copy");
			Assert::IsNotNull(v, L"getDistributie returneaza nullptr");
			Assert::AreEqual(v[1], (string)"B",
				L"getDistributie nu functioneaza corect");
			delete[] v; // Curatare deep copy
		}

		TEST_METHOD(testF_05puncte)
		{
			Film f("Test", "actiune");
			f.distributie = new string[1]{ "Vechi" }; // lungime 5
			f.nrActori = 1;

			// 1. Setare valida (lungime minima 3 + 1 = 4)
			string distr_noua[] = { "Actor1", "ActorB" }; // lungimi 6, 6
			f.setDistributie(distr_noua, 2);
			Assert::AreEqual(f.nrActori, 2, L"Setterul nu aplica noul nrActori");
			Assert::AreEqual(f.distributie[0], (string)"Actor1", L"Setterul nu aplica distributia valida");

			// 2. Setare invalida (nume prea scurt)
			string distr_invalida[] = { "Tom", "Jerry", "Ion"}; // lungime 3 < 4 (conditia este > 3, deci 4 e minim)
			f.setDistributie(distr_invalida, 3);
			Assert::AreEqual(f.nrActori, 2, L"Setterul aplica nrActori chiar daca datele sunt invalide");
			Assert::AreEqual(f.distributie[0], string("Actor1"), L"Setterul aplica distributia invalida");

			// 3. Setare invalida (un singur nume scurt)
			string distr_invalida2[] = { "A" };
			f.setDistributie(distr_invalida2, 1);
			Assert::AreEqual(f.nrActori, 2, L"Setterul aplica nrActori chiar daca datele sunt invalide");
			Assert::AreEqual(f.distributie[0], (string)"Actor1", L"Setterul aplica distributia invalida");
		}

		TEST_METHOD(testG_05puncte)
		{
			string distr[] = { "Leo", "Kate" };
			Film f1("Titanic", "drama");
			f1.distributie = distr;
			f1.nrActori = 2;

			Film f2 = f1;

			Assert::AreEqual(f1.titlu, f2.titlu,
				L"Constructorul de copiere nu copiaza corect titlu");
			Assert::AreEqual((int)f1.tipFilm, (int)f2.tipFilm,
				L"Constructorul de copiere nu copiaza corect tipFilm");
			Assert::AreEqual(f1.nrActori, f2.nrActori,
				L"Constructorul de copiere nu copiaza corect nrActori");
			Assert::IsFalse(f1.distributie == f2.distributie,
				L"Constructorul de copiere realizeaza shallow copy pentru distributie");
			Assert::AreEqual(f1.distributie[1], f2.distributie[1],
				L"Constructorul de copiere nu copiaza corect distributia");
			Assert::AreEqual(f1.distributie[0], f2.distributie[0],
				L"Constructorul de copiere nu copiaza corect distributia");
		}


		TEST_METHOD(testH_05puncte)
		{
			Film* p = new Film("Film", "actiune");
			string* vector = new string[2];
			p->distributie = vector;
			p->distributie[0] = "Actor1";
			p->distributie[1] = "Actor2";
			p->nrActori = 2;

			string* t = p->distributie;
			delete p;

			Assert::IsTrue(p->distributie != vector,
				L"Destructorul nu seteaza pointerul pe null dupa stergere");
		}

		TEST_METHOD(testI_1punct)
		{
			string distr1[] = { "A1", "A2" };
			Film c1("Film 1", "actiune");
			c1.distributie = distr1;
			c1.nrActori = 2;

			string distr2[] = { "B1", "B2", "B3" };
			Film c2("Film 2", "comedie");
			c2.distributie = distr2;
			c2.nrActori = 3;

			string* vector = c2.distributie; // Salvam adresa veche

			c2 = c1;

			Assert::AreEqual(c1.titlu, c2.titlu,
				L"Operator= nu copiaza corect titlu");
			Assert::AreEqual(c1.nrActori, c2.nrActori,
				L"Operator= nu copiaza corect nrActori");
			Assert::IsFalse(c1.distributie == c2.distributie,
				L"Operator= realizeaza shallow copy pentru distributie");
			Assert::AreEqual(c1.distributie[1], c2.distributie[1],
				L"Operator= nu copiaza corect distributia");

			// Testam memory leak prin verificarea adresei vechi.
			Assert::IsTrue(c1.distributie != vector,
				L"Operator= creeaza memory leak (nu a sters memoria veche)");

			c1 = c1; // Test auto-asignare
			Assert::AreEqual(c1.titlu, string("Film 1"),
				L"Operator= nu evita auto-asignarea");
		}

		TEST_METHOD(testJ_1punct)
		{
			// Caz 1: Distributie multipla
			Film f("Test", "actiune");
			f.distributie = new string[3]{ "Tom Cruise", "Nicole Kidman", "Jerry" };
			f.nrActori = 3;
			string rezultat1 = f.tiparireDistributie();
			Assert::AreEqual(rezultat1, string("Tom Cruise, Nicole Kidman, Jerry"),
				L"Metoda tiparireDistributie nu returneaza formatul corect (separator)");
			delete[] f.distributie;

			// Caz 2: Un singur actor
			f.distributie = new string[1]{ "Anonim" };
			f.nrActori = 1;
			string rezultat2 = f.tiparireDistributie();
			Assert::AreEqual(rezultat2, string("Anonim"),
				L"Metoda tiparireDistributie nu returneaza formatul corect (un singur element)");
			delete[] f.distributie;

			// Caz 3: Zero actori
			f.distributie = nullptr;
			f.nrActori = 0;
			string rezultat3 = f.tiparireDistributie();
			Assert::AreEqual(rezultat3, string(""),
				L"Metoda tiparireDistributie nu returneaza string vid pentru 0 actori");
		}

		TEST_METHOD(testK_1punct)
		{
			Film f1("S1", "sf"); // SF
			Film f2("A1", "actiune"); // Actiune
			Film f3("S2", "sf"); // SF
			Film f4("D1", "drama"); // Drama
			Film f5("S3", "sf"); // SF

			Film filme[] = { f1, f2, f3, f4, f5 };
			int rezultat = Film::numarFilmeSf(filme, 5);
			Assert::AreEqual(rezultat, 3,
				L"Metoda numarFilmeSf nu functioneaza corect");

			// Test cu zero filme
			int rezultat2 = Film::numarFilmeSf(nullptr, 0);
			Assert::AreEqual(rezultat2, 0,
				L"Metoda numarFilmeSf nu functioneaza corect pentru 0 elemente");
		}

		TEST_METHOD(testL_1punct)
		{
			Film f1; // titlu = "TBD"

			// Caz 1: Titlu este "TBD" -> ar trebui sa modifice
			f1 += "Avatar 2";
			Assert::AreEqual(f1.titlu, string("Avatar 2"),
				L"Operatorul += nu seteaza titlul cand este 'TBD'");

			// Caz 2: Titlu NU este "TBD" -> NU ar trebui sa modifice
			f1 += "New Title";
			Assert::AreEqual(f1.titlu, string("Avatar 2"),
				L"Operatorul += seteaza titlul chiar daca nu este 'TBD'");
		}

		TEST_METHOD(testM_1punct)
		{
			Film f("The Matrix", "sf");

			// Operator: film + string
			string rezultat = f + " Reloaded";
			Assert::AreEqual(rezultat, string("The Matrix Reloaded"),
				L"Operatorul + nu concateneaza corect titlul cu stringul primit");

			// Obiectul original nu trebuie modificat
			Assert::AreEqual(f.titlu, string("The Matrix"),
				L"Operatorul + modifica obiectul original");
		}
	};
}