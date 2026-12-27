#include "CppUnitTest.h"
#include <string>
#include <stdexcept>
#define private public
#include "..//OOP_Test/Subiect5.cpp"
#undef private

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

namespace UnitTests
{
	TEST_CLASS(TesteUnitare)
	{
	public:

		TEST_METHOD(testA_05puncte)
		{
			BiletFilm b;

			b.BaseClass::numeFilm = "Alt film";
			b.numeFilm = "Dune";
			Assert::AreNotEqual(b.BaseClass::numeFilm, b.numeFilm,
				L"Campul numeFilm nu este corect definit");

			b.BaseClass::tipBilet = -5;
			Assert::AreNotEqual(b.BaseClass::tipBilet, (int)b.tipBilet,
				L"Campul tipBilet nu este corect definit");
			Assert::AreEqual((int)b.tipBilet, 100, // 100 = pretIntreg (default)
				L"Campul tipBilet nu este corect initializat");

			b.BaseClass::nrLocuri = 5;
			b.nrLocuri = 7;
			Assert::AreNotEqual(b.BaseClass::nrLocuri, b.nrLocuri,
				L"Campul nrLocuri nu este corect definit");

			b.BaseClass::locuriOcupate = new bool[1];
			b.locuriOcupate = nullptr;
			Assert::AreNotEqual(b.BaseClass::locuriOcupate, b.locuriOcupate,
				L"Campul locuriOcupate nu este corect definit");
			delete[] b.BaseClass::locuriOcupate;
		}

		TEST_METHOD(testB_05puncte)
		{
			BiletFilm b;
			Assert::AreNotEqual(b.idBilet, -5, // -5 este valoarea din BaseClass
				L"Campul idBilet nu este corect definit");
		}

		TEST_METHOD(testC_05puncte)
		{
			BiletFilm b;
			Assert::AreEqual(b.idBilet, 1,
				L"Constructorul default nu initializeaza idBilet cu valoarea specificata (1)");
			Assert::AreEqual(b.numeFilm, (string)"N/A",
				L"Constructorul default nu initializeaza numeFilm cu valoarea specificata");
			Assert::AreEqual(b.nrLocuri, 0,
				L"Constructorul default nu initializeaza nrLocuri cu valoarea specificata");
			Assert::IsNull(b.locuriOcupate,
				L"Constructorul default nu initializeaza locuriOcupate cu nullptr");
			Assert::AreEqual((int)b.tipBilet, 100, // pretIntreg
				L"Constructorul default nu initializeaza tipBilet cu pretIntreg");
		}

		TEST_METHOD(testD_05puncte)
		{
			bool locuri[] = { true, false, true };
			int nrLocuri = 3;
			BiletFilm b(99, nrLocuri, locuri);

			Assert::AreEqual(b.idBilet, 99,
				L"Constructorul cu parametri nu initializeaza idBilet cu valoarea specificata");
			Assert::AreEqual(b.nrLocuri, nrLocuri,
				L"Constructorul cu parametri nu initializeaza nrLocuri cu valoarea specificata");

			Assert::IsNotNull(b.locuriOcupate,
				L"Constructorul cu parametri nu initializeaza locuriOcupate (nullptr)");
			Assert::IsFalse(b.locuriOcupate == locuri,
				L"Constructorul cu parametri realizeaza shallow copy pentru locuriOcupate");
			Assert::AreEqual(b.locuriOcupate[0], true,
				L"Constructorul cu parametri nu copiaza corect locuriOcupate");
			Assert::AreEqual(b.locuriOcupate[1], false,
				L"Constructorul cu parametri nu copiaza corect locuriOcupate");

			Assert::AreEqual(b.numeFilm, (string)"N/A",
				L"Constructorul cu parametri nu initializeaza numeFilm cu N/A");
			Assert::AreEqual((int)b.tipBilet, 100, // pretIntreg
				L"Constructorul cu parametri nu initializeaza tipBilet cu pretIntreg");
		}

		TEST_METHOD(testE_05puncte)
		{
			bool locuri[] = { true };
			BiletFilm b(1, 1, locuri);

			int val = b.getNrLocuri();
			Assert::AreEqual(val, 1,
				L"getNrLocuri nu functioneaza corect");

			bool* v = b.getLocuriOcupate();
			Assert::IsFalse(v == b.locuriOcupate,
				L"getLocuriOcupate realizeaza un shallow copy");
			Assert::IsNotNull(v, L"getLocuriOcupate returneaza nullptr");
			Assert::AreEqual(v[0], true,
				L"getLocuriOcupate nu functioneaza corect");
			delete[] v; // Curatare deep copy
		}

		TEST_METHOD(testF_05puncte)
		{
			BiletFilm b; // tipBilet = 100

			b.setTipBilet(true);
			Assert::AreEqual((int)b.tipBilet, 50, // reducereStudent
				L"setTipBilet nu functioneaza corect pentru true");

			b.setTipBilet(false);
			Assert::AreEqual((int)b.tipBilet, 100, // pretIntreg
				L"setTipBilet nu functioneaza corect pentru false");

			b.setTipBilet(true);
			Assert::AreEqual((int)b.tipBilet, 50, // reducereStudent
				L"setTipBilet nu functioneaza corect dupa doua apeluri");
		}

		TEST_METHOD(testG_05puncte)
		{
			bool locuri[] = { false, true };
			BiletFilm b(5, 2, locuri);
			b.numeFilm = "Avatar";
			b.setTipBilet(true); // 50

			BiletFilm c = b;

			Assert::AreEqual(b.idBilet, c.idBilet,
				L"Constructorul de copiere nu copiaza corect idBilet (const)");
			Assert::AreEqual(b.numeFilm, c.numeFilm,
				L"Constructorul de copiere nu copiaza corect numeFilm");
			Assert::AreEqual((int)b.tipBilet, (int)c.tipBilet,
				L"Constructorul de copiere nu copiaza corect tipBilet");
			Assert::AreEqual(b.nrLocuri, c.nrLocuri,
				L"Constructorul de copiere nu copiaza corect nrLocuri");
			Assert::IsFalse(b.locuriOcupate == c.locuriOcupate,
				L"Constructorul de copiere realizeaza shallow copy pentru locuriOcupate");
			Assert::AreEqual(b.locuriOcupate[1], c.locuriOcupate[1],
				L"Constructorul de copiere nu copiaza corect locuriOcupate");
		}


		TEST_METHOD(testH_05puncte)
		{
			BiletFilm* p = new BiletFilm(1, 2, nullptr);
			bool* vector = new bool[2];
			p->locuriOcupate = vector;
			p->locuriOcupate[0] = true;
			p->locuriOcupate[1] = false;
			p->nrLocuri = 2;

			bool* t = p->locuriOcupate;
			delete p;

			Assert::IsTrue(p->locuriOcupate != vector,
				L"Destructorul nu seteaza pointerul pe null dupa stergere");
			Assert::IsTrue(*(t + 1) != false, // Test proxy pentru eliberarea memoriei
				L"Destructorul nu sterge zona de memorie alocata dinamic");
		}

		TEST_METHOD(testI_1punct)
		{
			bool locuri1[] = { true, false, true };
			BiletFilm c1(10, 3, locuri1);
			c1.numeFilm = "Inception";

			bool locuri2[] = { false };
			BiletFilm c2(20, 1, locuri2);
			c2.numeFilm = "Matrix";

			bool* vector = c2.locuriOcupate;

			c2 = c1;

			Assert::AreEqual(c1.numeFilm, c2.numeFilm,
				L"Operator= nu copiaza corect numeFilm");
			Assert::AreEqual(c1.nrLocuri, c2.nrLocuri,
				L"Operator= nu copiaza corect nrLocuri");
			Assert::IsFalse(c1.locuriOcupate == c2.locuriOcupate,
				L"Operator= realizeaza shallow copy pentru locuriOcupate");
			Assert::AreEqual(c1.locuriOcupate[2], c2.locuriOcupate[2],
				L"Operator= nu copiaza corect locuriOcupate");

			Assert::IsTrue(*(vector) != false, // Test proxy pentru eliberarea memoriei vechi
				L"Operator= creeaza memory leak");

			c1 = c1; // Test auto-asignare
			Assert::AreEqual(c1.numeFilm, (string)"Inception",
				L"Operator= nu evita auto-asignarea");
		}

		TEST_METHOD(testJ_1punct)
		{
			// Caz 1: Sold out (Toate true)
			bool locuri1[] = { true, true, true };
			BiletFilm b1(1, 3, locuri1);
			Assert::IsTrue(b1.soldOut(),
				L"Metoda soldOut nu functioneaza corect cand toate locurile sunt ocupate");

			// Caz 2: Nu e sold out (Un loc fals)
			bool locuri2[] = { true, false, true };
			BiletFilm b2(2, 3, locuri2);
			Assert::IsFalse(b2.soldOut(),
				L"Metoda soldOut nu functioneaza corect cand sunt locuri libere");

			// Caz 3: Zero locuri
			BiletFilm b0;
			Assert::IsTrue(b0.soldOut(), // 0 locuri ocupate din 0 locuri
				L"Metoda soldOut nu functioneaza corect pentru 0 locuri");
		}

		TEST_METHOD(testK_1punct)
		{
			BiletFilm b1(1, 1, nullptr);
			b1.setTipBilet(true); // Student (50)

			BiletFilm b2(2, 1, nullptr);
			b2.setTipBilet(false); // Intreg (100)

			BiletFilm b3(3, 1, nullptr);
			b3.setTipBilet(true); // Student (50)

			BiletFilm bilete[] = { b1, b2, b3 };
			int rezultat = BiletFilm::numarSpectatoriStudenti(bilete, 3);
			Assert::AreEqual(rezultat, 2,
				L"Metoda numarSpectatoriStudenti nu functioneaza corect");

			// Test cu zero bilete
			int rezultat2 = BiletFilm::numarSpectatoriStudenti(nullptr, 0);
			Assert::AreEqual(rezultat2, 0,
				L"Metoda numarSpectatoriStudenti nu functioneaza corect pentru 0 elemente");
		}

		TEST_METHOD(testL_1punct)
		{
			bool locuri[] = { true };
			BiletFilm b1(1, 1, locuri);
			b1.numeFilm = "Film X";
			b1.setTipBilet(false); // 100 (pretIntreg)

			// 1. Flip de la PretIntreg la ReducereStudent
			BiletFilm b2 = !b1;

			Assert::AreEqual((int)b1.tipBilet, 100, // Originalul nu trebuie modificat
				L"Operatorul ! modifica obiectul original");
			Assert::AreEqual((int)b2.tipBilet, 50, // Noul bilet este ReducereStudent
				L"Operatorul ! nu schimba corect tipBilet (100 -> 50)");

			// Verificare deep copy si const
			Assert::AreEqual(b1.idBilet, b2.idBilet, L"Operatorul ! nu copiaza corect idBilet");
			Assert::IsFalse(b1.locuriOcupate == b2.locuriOcupate, L"Operatorul ! face shallow copy");


			// 2. Flip de la ReducereStudent la PretIntreg
			BiletFilm b3(3, 1, locuri);
			b3.setTipBilet(true); // 50 (ReducereStudent)

			BiletFilm b4 = !b3;
			Assert::AreEqual((int)b3.tipBilet, 50, // Originalul nu trebuie modificat
				L"Operatorul ! modifica obiectul original");
			Assert::AreEqual((int)b4.tipBilet, 100, // Noul bilet este PretIntreg
				L"Operatorul ! nu schimba corect tipBilet (50 -> 100)");
		}

		TEST_METHOD(testM_1punct)
		{
			BiletFilm b1;
			b1.numeFilm = "Film A";

			BiletFilm b2;
			b2.numeFilm = "Film B";

			BiletFilm b3;
			b3.numeFilm = "Film A";

			// Caz 1: Filme diferite -> TRUE
			Assert::IsTrue(b1 != b2,
				L"Operatorul != returneaza false pentru filme cu nume diferite");

			// Caz 2: Filme identice -> FALSE
			Assert::IsFalse(b1 != b3,
				L"Operatorul != returneaza true pentru filme cu nume identice");
		}
	};
}