#include "CppUnitTest.h"
#include<math.h>
#define private public
#include "..//OOP_Test/Subiect1.cpp"
#undef private

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

namespace UnitTests
{
	TEST_CLASS(TesteUnitare)
	{
	public:
		TEST_METHOD(testA_05puncte)
		{
			BauturaCalda cb;
			cb.BaseClass::denumire = "un string oarecare";
			cb.denumire = "Latte";
			Assert::AreNotEqual(cb.BaseClass::denumire, cb.denumire,
				L"Campul denumire nu este corect definit");

			cb.BaseClass::tipBautura = -5;
			Assert::AreNotEqual(cb.BaseClass::tipBautura, (int)cb.tipBautura,
				L"Campul tipBautura nu este corect definit");
			Assert::AreNotEqual((int)cb.tipBautura, -5,
				L"Campul tipBautura nu este corect initializat");

			cb.BaseClass::nrIngrediente = 5;
			cb.nrIngrediente = 7;
			Assert::AreNotEqual(cb.BaseClass::nrIngrediente, cb.nrIngrediente,
				L"Campul nrIngrediente nu este corect definit");

			cb.BaseClass::cantitatiIngrediente = new int[1];
			cb.cantitatiIngrediente = nullptr;
			Assert::AreNotEqual(cb.BaseClass::cantitatiIngrediente, cb.cantitatiIngrediente,
				L"Campul cantitatiIngrediente nu este corect definit");
		}

		TEST_METHOD(testB_05puncte)
		{
			BauturaCalda cb;
			Assert::AreNotEqual(cb.BaseClass::denumireCafenea, cb.denumireCafenea,
				L"Campul denumireCafenea nu este corect definit");
			Assert::AreEqual(cb.denumireCafenea, string("10ToGo"),
				L"Campul denumireCafenea nu este corect initializat");
			Assert::AreNotEqual(cb.codCasaDeMarcat, -1,
				L"Campul codCasaDeMarcat nu este corect definit");
		}

		TEST_METHOD(testC_05puncte)
		{
			BauturaCalda cb;
			Assert::AreEqual(cb.denumire, (string)"N/A",
				L"Constructorul default nu initializeaza denumire cu valoarea specificata");
			Assert::AreEqual(cb.nrIngrediente, 0,
				L"Constructorul default nu initializeaza nrIngrediente cu valoarea specificata");
			Assert::IsNull(cb.cantitatiIngrediente,
				L"Constructorul default nu initializeaza cantitatiIngrediente cu valoarea specificata");
			Assert::AreEqual(cb.codCasaDeMarcat, 0,
				L"Constructorul default nu initializeaza codCasaDeMarcat cu valoare specificata");
			Assert::AreEqual((int)cb.tipBautura, 200,
				L"Constructorul default nu initializeaza tipBautura cu valoare specificata");
		}

		TEST_METHOD(testD_05puncte)
		{
			BauturaCalda cb(1234, "Ceai Verde", "ceai");
			Assert::AreEqual(cb.denumire, (string)"Ceai Verde",
				L"Constructorul cu parametri nu initializeaza denumire cu valoarea specificata");
			Assert::AreEqual(cb.nrIngrediente, 1,
				L"Constructorul cu parametri nu initializeaza nrIngrediente cu valoare specificata");
			Assert::IsNotNull(cb.cantitatiIngrediente,
				L"Constructorul cu parametri nu initializeaza cantitatiIngrediente cu valoarea specificata");
			Assert::AreEqual(cb.cantitatiIngrediente[0], 500,
				L"Constructorul cu parametri nu initializeaza cantitatiIngrediente cu valoare specificata");
			Assert::AreEqual(cb.codCasaDeMarcat, 1234,
				L"Constructorul cu parametri nu initializeaza codCasaDeMarcat cu valoare specificata");
			Assert::AreEqual((int)cb.tipBautura, 100,
				L"Constructorul cu parametri nu initializeaza tipBautura cu valoare specificata");

			BauturaCalda cb2(456, "Espresso", "cafea");
			Assert::AreEqual(cb2.denumire, (string)"Espresso",
				L"Constructorul cu parametri nu initializeaza denumire cu valoarea specificata");
			Assert::AreEqual(cb2.nrIngrediente, 1,
				L"Constructorul cu parametri nu initializeaza nrIngrediente cu valoare specificata");
			Assert::AreEqual(cb2.cantitatiIngrediente[0], 500,
				L"Constructorul cu parametri nu initializeaza cantitatiIngrediente cu valoare specificata");
			Assert::AreEqual(cb2.codCasaDeMarcat, 456,
				L"Constructorul cu parametri nu initializeaza codCasaDeMarcat cu valoare specificata");
			Assert::AreEqual((int)cb2.tipBautura, 200,
				L"Constructorul cu parametri nu initializeaza tipBautura cu valoare specificata");
		}

		TEST_METHOD(testE_05puncte)
		{
			BauturaCalda cb(4, "Latte", "cafea");
			int val = cb.getNrIngrediente();
			Assert::AreEqual(val, 1,
				L"getNrIngrediente nu functioneaza corect");

			int* v = cb.getCantitati();
			Assert::IsFalse(v == cb.cantitatiIngrediente,
				L"getCantitati realizeaza un shallow copy");
			Assert::AreEqual(v[0], 500,
				L"getCantitati nu functioneaza corect");
			delete[] v;
		}

		TEST_METHOD(testF_05puncte)
		{
			BauturaCalda cb(5, "Americano", "cafea");
			int sume[] = { 100, 200, 300 };
			cb.setCantitati(sume, 3);

			Assert::IsFalse(sume == cb.cantitatiIngrediente,
				L"setCantitati realizeaza un shallow copy");
			Assert::AreEqual(cb.cantitatiIngrediente[0], 100,
				L"setCantitati nu functioneaza corect");
			Assert::AreEqual(cb.cantitatiIngrediente[1], 200,
				L"setCantitati nu functioneaza corect");
			Assert::AreEqual(cb.cantitatiIngrediente[2], 300,
				L"setCantitati nu functioneaza corect");
			Assert::AreEqual(cb.nrIngrediente, 3,
				L"setCantitati nu functioneaza corect");

			int alte_sume[] = { 20, 70 };
			int* oldArray = cb.cantitatiIngrediente;
			cb.setCantitati(alte_sume, 2);
			Assert::IsFalse(alte_sume == cb.cantitatiIngrediente,
				L"setCantitati realizeaza un shallow copy");
			Assert::AreEqual(cb.cantitatiIngrediente[0], 20,
				L"setCantitati nu functioneaza corect");
			Assert::AreEqual(cb.cantitatiIngrediente[1], 70,
				L"setCantitati nu functioneaza corect");
			Assert::AreEqual(cb.nrIngrediente, 2,
				L"setCantitati nu functioneaza corect");

			Assert::IsTrue(oldArray[1] != 200,
				L"setCantitati creeaza memory leak");

			int* v = cb.getCantitati();
			Assert::IsFalse(v == cb.cantitatiIngrediente,
				L"setCantitati realizeaza un shallow copy");
			Assert::AreEqual(cb.cantitatiIngrediente[0], 20,
				L"setCantitati nu functioneaza corect");
			Assert::AreEqual(cb.cantitatiIngrediente[1], 70,
				L"setCantitati nu functioneaza corect");
			delete[] v;
		}

		TEST_METHOD(testG_05puncte)
		{
			BauturaCalda cb(2, "Cappuccino", "cafea");
			cb.cantitatiIngrediente = new int[3];
			cb.cantitatiIngrediente[0] = 200;
			cb.cantitatiIngrediente[1] = 201;
			cb.cantitatiIngrediente[2] = 105;
			cb.nrIngrediente = 3;

			BauturaCalda c = cb;

			Assert::AreEqual(cb.denumire, c.denumire,
				L"Constructorul nu copiaza corect denumirea");
			Assert::AreEqual((int)cb.tipBautura, (int)c.tipBautura,
				L"Constructorul nu copiaza corect tipBautura");
			Assert::IsTrue(cb.codCasaDeMarcat == c.codCasaDeMarcat,
				L"Constructorul nu copiaza corect codCasaDeMarcat");
			Assert::IsTrue(cb.nrIngrediente == c.nrIngrediente,
				L"Constructorul nu copiaza corect nrIngrediente");
			Assert::IsFalse(cb.cantitatiIngrediente == c.cantitatiIngrediente,
				L"Constructorul nu copiaza corect vectorul de cantitati (shallow copy)");
			Assert::AreEqual(cb.cantitatiIngrediente[0], c.cantitatiIngrediente[0],
				L"Constructorul nu copiaza corect vectorul de cantitati");
			Assert::AreEqual(cb.cantitatiIngrediente[1], c.cantitatiIngrediente[1],
				L"Constructorul nu copiaza corect vectorul de cantitati");
			Assert::AreEqual(cb.cantitatiIngrediente[2], c.cantitatiIngrediente[2],
				L"Constructorul nu copiaza corect vectorul de cantitati");
		}


		TEST_METHOD(testH_05puncte)
		{
			BauturaCalda* p = new BauturaCalda(2, "Ceai Negru", "ceai");
			int* vector = new int[3];
			p->cantitatiIngrediente = vector;
			p->cantitatiIngrediente[0] = 200;
			p->cantitatiIngrediente[1] = 201;
			p->cantitatiIngrediente[2] = 105;
			p->nrIngrediente = 3;
			int* t = p->cantitatiIngrediente;
			delete p;
			Assert::IsTrue(p->cantitatiIngrediente != vector,
				L"Destructorul nu sterge zona de memorie alocata dinamic");
			Assert::IsTrue(*(t + 1) != 201,
				L"Destructorul nu sterge zona de memorie alocata dinamic");
		}

		TEST_METHOD(testI_1punct)
		{
			BauturaCalda c1(2, "Americano", "cafea");
			c1.cantitatiIngrediente = new int[3];
			c1.cantitatiIngrediente[0] = 200;
			c1.cantitatiIngrediente[1] = 201;
			c1.cantitatiIngrediente[2] = 105;
			c1.nrIngrediente = 3;

			BauturaCalda c2(3, "Ceai Fructe", "ceai");
			c2.cantitatiIngrediente = new int[2];
			c2.cantitatiIngrediente[0] = 99;
			c2.cantitatiIngrediente[1] = 98;
			c2.nrIngrediente = 2;

			int* vector = c2.cantitatiIngrediente;

			c2 = c1;

			Assert::AreEqual(c1.denumire, c2.denumire,
				L"Operator= nu copiaza corect denumire");
			Assert::AreEqual((int)c1.tipBautura, (int)c2.tipBautura,
				L"Operator= nu copiaza corect tipBautura");
			Assert::IsTrue(c1.nrIngrediente == c2.nrIngrediente,
				L"Operator= nu copiaza corect nrIngrediente");
			Assert::IsFalse(c1.cantitatiIngrediente == c2.cantitatiIngrediente,
				L"Operator= nu copiaza corect vectorul de cantitati (shallow copy)");
			Assert::AreEqual(c1.cantitatiIngrediente[0], c2.cantitatiIngrediente[0],
				L"Operator= nu copiaza corect vectorul de cantitati");
			Assert::AreEqual(c1.cantitatiIngrediente[1], c2.cantitatiIngrediente[1],
				L"Operator= nu copiaza corect vectorul de cantitati");
			Assert::AreEqual(c1.cantitatiIngrediente[2], c2.cantitatiIngrediente[2],
				L"Operator= nu copiaza corect vectorul de cantitati");
			Assert::IsTrue(*(vector + 1) != 98,
				L"Operator= creeaza memory leak");

			c1 = c1;

			Assert::AreEqual(c1.cantitatiIngrediente[2], 105,
				L"Operator= nu evita auto-asignarea");
		}

		TEST_METHOD(testJ_1punct)
		{
			BauturaCalda* p = new BauturaCalda(2, "Espresso", "cafea");
			int* vector = new int[3];
			p->cantitatiIngrediente = vector;
			p->cantitatiIngrediente[0] = 50;
			p->cantitatiIngrediente[1] = 30;
			p->cantitatiIngrediente[2] = 20;
			p->nrIngrediente = 3;
			float pret = p->calculPret();

			Assert::IsTrue(fabs(pret - 10.0f) < 0.01,
				L"Metoda calculPret nu functioneaza corect pentru cafea");

			BauturaCalda* q = new BauturaCalda(3, "Ceai Verde", "ceai");
			int* vector2 = new int[2];
			q->cantitatiIngrediente = vector2;
			q->cantitatiIngrediente[0] = 100;
			q->cantitatiIngrediente[1] = 100;
			q->nrIngrediente = 2;
			pret = q->calculPret();
			Assert::IsTrue(fabs(pret - 10.0f) < 0.01,
				L"Metoda calculPret nu functioneaza corect pentru ceai");

			delete p;
			delete q;
		}

		TEST_METHOD(testK_1punct)
		{
			BauturaCalda* p = new BauturaCalda(2, "Cafea Scumpa", "cafea");
			p->cantitatiIngrediente = new int[1];
			p->cantitatiIngrediente[0] = 200;
			p->nrIngrediente = 1;

			BauturaCalda* q = new BauturaCalda(3, "Ceai Ieftin", "ceai");
			q->cantitatiIngrediente = new int[1];
			q->cantitatiIngrediente[0] = 100;
			q->nrIngrediente = 1;

			BauturaCalda bauturi[] = { *p, *q };
			string rezultat = BauturaCalda::ceaMaiIeftinaBautura(bauturi, 2);
			string name = "Ceai Ieftin";
			Assert::AreEqual(rezultat, name,
				L"Metoda ceaMaiIeftinaBautura nu functioneaza corect");

			p->cantitatiIngrediente[0] = 10;
			bauturi[0] = *p;
			rezultat = BauturaCalda::ceaMaiIeftinaBautura(bauturi, 2);
			name = "Cafea Scumpa";
			Assert::AreEqual(rezultat, name,
				L"Metoda ceaMaiIeftinaBautura nu functioneaza corect");

			delete p;
			delete q;
		}

		TEST_METHOD(testL_1punct)
		{
			BauturaCalda cb(4, "Latte", "cafea");
			cb.cantitatiIngrediente = new int[3];
			cb.cantitatiIngrediente[0] = 99;
			cb.cantitatiIngrediente[1] = 98;
			cb.cantitatiIngrediente[2] = 100;
			cb.nrIngrediente = 3;

			BauturaCalda c = cb--;

			Assert::AreEqual(cb.nrIngrediente, 3,
				L"Operatorul -- nu trebuie sa modifice nrIngrediente");
			Assert::AreEqual(cb.cantitatiIngrediente[0], 98,
				L"Operatorul -- nu modifica corect cantitatiIngrediente");
			Assert::AreEqual(cb.cantitatiIngrediente[1], 97,
				L"Operatorul -- nu modifica corect cantitatiIngrediente");
			Assert::AreEqual(cb.cantitatiIngrediente[2], 99,
				L"Operatorul -- nu modifica corect cantitatiIngrediente");
			Assert::AreEqual(c.cantitatiIngrediente[0], 99,
				L"Operatorul -- nu este cel postfixat");
		}

		TEST_METHOD(testM_1punct)
		{
			BauturaCalda cb(2, "Americano", "cafea");
			cb.cantitatiIngrediente = new int[2];
			cb.cantitatiIngrediente[0] = 100;
			cb.cantitatiIngrediente[1] = 50;
			cb.nrIngrediente = 2;

			float r = (float)cb;

			Assert::IsTrue(fabs(r - 15.0f) < 0.01,
				L"Operatorul de cast la float nu functioneaza corect");

			cb.cantitatiIngrediente[1] = 100;

			r = (float)cb;

			Assert::IsTrue(fabs(r - 20.0f) < 0.01,
				L"Operatorul de cast la float nu functioneaza corect");
		}
	};
}