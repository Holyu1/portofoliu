#include "CppUnitTest.h"
#include<math.h>
#define private public
#include "..//OOP_Test/Subiect3.cpp"
#undef private

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

namespace UnitTests
{
	TEST_CLASS(TesteUnitare)
	{
	public:

		TEST_METHOD(testA_05puncte)
		{
			LinieMijlocTransport cb;
			cb.BaseClass::indicativ = -1;
			cb.indicativ = 100;
			Assert::AreNotEqual(cb.BaseClass::indicativ, (short)cb.indicativ,
				L"Campul indicativ nu este corect definit");

			cb.BaseClass::tipMijlocTransport = -5;
			Assert::AreNotEqual(cb.BaseClass::tipMijlocTransport, (int)cb.tipMijlocTransport,
				L"Campul tipMijlocTransport nu este corect definit");

			cb.BaseClass::nrStatii = 5;
			cb.nrStatii = 7;
			Assert::AreNotEqual(cb.BaseClass::nrStatii, cb.nrStatii,
				L"Campul nrStatii nu este corect definit");

			cb.BaseClass::distante = new float[1];
			cb.distante = nullptr;
			Assert::AreNotEqual(cb.BaseClass::distante, cb.distante,
				L"Campul distante nu este corect definit");
		}

		TEST_METHOD(testB_05puncte)
		{
			LinieMijlocTransport cb;
			Assert::AreNotEqual(cb.BaseClass::denumireSocietateTransport, cb.denumireSocietateTransport,
				L"Campul denumireSocietateTransport nu este corect definit");
			Assert::AreEqual(cb.denumireSocietateTransport, string("STB"),
				L"Campul denumireSocietateTransport nu este corect initializat");
		}

		TEST_METHOD(testC_05puncte)
		{
			LinieMijlocTransport cb;
			Assert::AreEqual(cb.indicativ, (short)0,
				L"Constructorul default nu initializeaza indicativ cu valoarea specificata");
			Assert::AreEqual(cb.nrStatii, 0,
				L"Constructorul default nu initializeaza nrStatii cu valoarea specificata");
			Assert::IsNull(cb.distante,
				L"Constructorul default nu initializeaza distante cu valoarea specificata");
			Assert::AreEqual((int)cb.tipMijlocTransport, 10, // autobuz
				L"Constructorul default nu initializeaza tipMijlocTransport cu valoare specificata");
		}

		TEST_METHOD(testD_05puncte)
		{
			float dist[] = { 10.1f, 10.2f, 10.3f };
			int nrStatii = 4;
			LinieMijlocTransport cb(104, nrStatii, dist);

			Assert::AreEqual(cb.indicativ, (short)104,
				L"Constructorul cu parametri nu initializeaza indicativ cu valoarea specificata");
			Assert::AreEqual(cb.nrStatii, nrStatii,
				L"Constructorul cu parametri nu initializeaza nrStatii cu valoarea specificata");
			Assert::IsNotNull(cb.distante,
				L"Constructorul cu parametri nu initializeaza distante (nullptr)");
			Assert::IsFalse(cb.distante == dist,
				L"Constructorul cu parametri realizeaza shallow copy pentru distante");
			Assert::IsTrue(fabs(cb.distante[0] - 10.1f) < 0.01,
				L"Constructorul cu parametri nu initializeaza distante cu valoarea specificata");
			Assert::IsTrue(fabs(cb.distante[2] - 10.3f) < 0.01,
				L"Constructorul cu parametri nu initializeaza distante cu valoarea specificata");
			Assert::AreEqual((int)cb.tipMijlocTransport, 10,
				L"Constructorul cu parametri nu initializeaza tipMijlocTransport cu autobuz");
		}

		TEST_METHOD(testE_05puncte)
		{
			float dist[] = { 10.1f };
			LinieMijlocTransport cb(1, 2, dist);

			int val = cb.getNrStatii();
			Assert::AreEqual(val, 2,
				L"getNrStatii nu functioneaza corect");

			float* v = cb.getDistante();
			Assert::IsFalse(v == cb.distante,
				L"getDistante realizeaza un shallow copy");
			Assert::IsNotNull(v, L"getDistante returneaza nullptr");
			Assert::IsTrue(fabs(v[0] - 10.1f) < 0.01,
				L"getDistante nu functioneaza corect");
			delete[] v;
		}

		TEST_METHOD(testF_05puncte)
		{
			LinieMijlocTransport cb;
			cb.setTipMijlocTransport("troleibuz");
			Assert::AreEqual((int)cb.tipMijlocTransport, 20,
				L"setTipMijlocTransport nu functioneaza corect pentru 'troleibuz'");

			cb.setTipMijlocTransport("tramvai");
			Assert::AreEqual((int)cb.tipMijlocTransport, 30,
				L"setTipMijlocTransport nu functioneaza corect pentru 'tramvai'");

			cb.setTipMijlocTransport("autobuz");
			Assert::AreEqual((int)cb.tipMijlocTransport, 10,
				L"setTipMijlocTransport nu functioneaza corect pentru 'autobuz'");

			cb.setTipMijlocTransport("metrou");
			Assert::AreEqual((int)cb.tipMijlocTransport, 10,
				L"setTipMijlocTransport nu ignora valorile invalide");
		}

		TEST_METHOD(testG_05puncte)
		{
			float dist[] = { 1.1f, 2.2f };
			LinieMijlocTransport cb(100, 3, dist);

			LinieMijlocTransport c = cb;

			Assert::AreEqual(cb.indicativ, c.indicativ,
				L"Constructorul de copiere nu copiaza corect indicativ");
			Assert::AreEqual((int)cb.tipMijlocTransport, (int)c.tipMijlocTransport,
				L"Constructorul de copiere nu copiaza corect tipMijlocTransport");
			Assert::AreEqual(cb.nrStatii, c.nrStatii,
				L"Constructorul de copiere nu copiaza corect nrStatii");
			Assert::IsFalse(cb.distante == c.distante,
				L"Constructorul de copiere nu copiaza corect vectorul de distante (shallow copy)");
			Assert::IsNotNull(c.distante, L"Constructorul de copiere nu aloca memorie");
			Assert::IsTrue(fabs(cb.distante[0] - c.distante[0]) < 0.01,
				L"Constructorul de copiere nu copiaza corect vectorul de distante");
			Assert::IsTrue(fabs(cb.distante[1] - c.distante[1]) < 0.01,
				L"Constructorul de copiere nu copiaza corect vectorul de distante");
		}


		TEST_METHOD(testH_05puncte)
		{
			LinieMijlocTransport* p = new LinieMijlocTransport(1, 3, nullptr);
			float* vector = new float[2];
			p->distante = vector;
			p->distante[0] = 200.0f;
			p->distante[1] = 201.0f;
			p->nrStatii = 3;

			float* t = p->distante;
			delete p;

			Assert::IsTrue(p->distante != vector,
				L"Destructorul nu seteaza pointerul pe null dupa stergere");
			Assert::IsTrue(*(t + 1) != 201.0f,
				L"Destructorul nu sterge zona de memorie alocata dinamic");
		}

		TEST_METHOD(testI_1punct)
		{
			float dist1[] = { 1.1f, 2.2f, 3.3f };
			LinieMijlocTransport c1(100, 4, dist1);

			float dist2[] = { 5.5f, 6.6f };
			LinieMijlocTransport c2(200, 3, dist2);

			float* vector = c2.distante;

			c2 = c1;

			Assert::AreEqual(c1.indicativ, c2.indicativ,
				L"Operator= nu copiaza corect indicativ");
			Assert::AreEqual((int)c1.tipMijlocTransport, (int)c2.tipMijlocTransport,
				L"Operator= nu copiaza corect tipMijlocTransport");
			Assert::AreEqual(c1.nrStatii, c2.nrStatii,
				L"Operator= nu copiaza corect nrStatii");
			Assert::IsFalse(c1.distante == c2.distante,
				L"Operator= nu copiaza corect vectorul de distante (shallow copy)");
			Assert::IsTrue(fabs(c1.distante[0] - c2.distante[0]) < 0.01,
				L"Operator= nu copiaza corect vectorul de distante");
			Assert::IsTrue(fabs(c1.distante[2] - c2.distante[2]) < 0.01,
				L"Operator= nu copiaza corect vectorul de distante");

			Assert::IsTrue(*(vector + 1) != 6.6f,
				L"Operator= creeaza memory leak");

			c1 = c1;
			Assert::IsTrue(fabs(c1.distante[2] - 3.3f) < 0.01,
				L"Operator= nu evita auto-asignarea");
		}

		TEST_METHOD(testJ_1punct)
		{
			float dist[] = { 1.5f, 2.5f, 3.0f };
			LinieMijlocTransport cb(1, 4, dist);

			double total = cb.calculDistantaTotala();
			Assert::IsTrue(fabs(total - 7.0) < 0.01,
				L"Metoda calculDistantaTotala nu functioneaza corect");

			LinieMijlocTransport c0;
			total = c0.calculDistantaTotala();
			Assert::IsTrue(fabs(total - 0.0) < 0.01,
				L"Metoda calculDistantaTotala nu functioneaza corect pt 0 statii");

			c0.nrStatii = 1;
			total = c0.calculDistantaTotala();
			Assert::IsTrue(fabs(total - 0.0) < 0.01,
				L"Metoda calculDistantaTotala nu functioneaza corect pt 1 statie");
		}

		TEST_METHOD(testK_1punct)
		{
			float dist_p[] = { 10.0f, 10.0f };
			LinieMijlocTransport* p = new LinieMijlocTransport(100, 3, dist_p);

			float dist_q[] = { 20.0f, 20.0f };
			LinieMijlocTransport* q = new LinieMijlocTransport(101, 3, dist_q);

			LinieMijlocTransport linii[] = { *p, *q };
			short rezultat = LinieMijlocTransport::ceaMaiLungaLinie(linii, 2);
			Assert::AreEqual(rezultat, (short)101,
				L"Metoda ceaMaiLungaLinie nu functioneaza corect");

			q->distante[0] = 0;
			q->distante[1] = 10;

			rezultat = LinieMijlocTransport::ceaMaiLungaLinie(linii, 2);
			Assert::AreEqual(rezultat, (short)101,
				L"Metoda ceaMaiLungaLinie nu functioneaza corect dupa modificare");

			delete p;
			delete q;
		}

		TEST_METHOD(testL_1punct)
		{
			LinieMijlocTransport cb;

			cb.indicativ = 68;
			cb.tipMijlocTransport = (TipMijlocTransport)10;
			Assert::IsTrue(!cb, L"Operator! false pt troleu (68) operat de autobuz");

			cb.indicativ = 68;
			cb.tipMijlocTransport = (TipMijlocTransport)20;
			Assert::IsFalse(!cb, L"Operator! true pt troleu (68) operat de troleu");

			cb.indicativ = 32;
			cb.tipMijlocTransport = (TipMijlocTransport)10;
			Assert::IsFalse(!cb, L"Operator! true pt tramvai (32) operat de autobuz");

			cb.indicativ = 105;
			cb.tipMijlocTransport = (TipMijlocTransport)10;
			Assert::IsFalse(!cb, L"Operator! true pt autobuz (105) operat de autobuz");

			cb.indicativ = 50;
			cb.tipMijlocTransport = (TipMijlocTransport)10;
			Assert::IsTrue(!cb, L"Operator! false pt troleu (50) operat de autobuz");

			cb.indicativ = 99;
			cb.tipMijlocTransport = (TipMijlocTransport)10;
			Assert::IsTrue(!cb, L"Operator! false pt troleu (99) operat de autobuz");
		}

		TEST_METHOD(testM_1punct)
		{
			float dist[] = { 1.0f, 2.0f };
			LinieMijlocTransport l1(100, 3, dist);

			short linie = l1 + 20;

			Assert::AreEqual(l1.indicativ, (short)100,
				L"Operator+ modifica indicativul obiectului original");
			Assert::AreEqual(linie, (short)120,
				L"Operator+ nu aduna corect valoarea la indicativ");

			short linie2 = l1 + 200;

			Assert::AreEqual(l1.indicativ, (short)100,
				L"Operator+ modifica indicativul obiectului original");
			Assert::AreEqual(linie2, (short)300,
				L"Operator+ nu aduna corect valoarea la indicativ");
		}
	};
}