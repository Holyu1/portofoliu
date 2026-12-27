#include "CppUnitTest.h"
#include<math.h>
#define private public
#include "..//OOP_Test/Subiect2.cpp"
#undef private

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

namespace UnitTests
{
	TEST_CLASS(TesteUnitare)
	{
	public:

		TEST_METHOD(testA_05puncte) // Enum + Atribute
		{
			ComandaCafea c;
			c.BaseClass::denumireProdus = new char[5];
			strcpy_s(c.BaseClass::denumireProdus, 5, "ceva");
			c.denumireProdus = new char[6];
			strcpy_s(c.denumireProdus, 6, "abcde");
			Assert::AreNotEqual(c.BaseClass::denumireProdus, c.denumireProdus,
				L"Campul denumireProdus nu este corect definit");

			c.BaseClass::timpDeAsteptare = 55;
			c.timpDeAsteptare = 75;
			Assert::AreNotEqual(c.BaseClass::timpDeAsteptare, c.timpDeAsteptare,
				L"Campul timpDeAsteptare nu este corect definit");

			c.BaseClass::pret = 75.5;
			c.pret = 20.3;
			Assert::IsFalse(fabs(c.BaseClass::pret - c.pret) < 0.01,
				L"Campul pret nu este corect definit");

			c.BaseClass::tipComanda = -5;
			Assert::AreNotEqual(c.BaseClass::tipComanda, (int)c.tipComanda,
				L"Campul tipComanda nu este corect definit");
			Assert::AreEqual((int)c.tipComanda, 5,
				L"Campul tipComanda nu este corect initializat (toStay)");
		}

		TEST_METHOD(testB_05puncte) // Atribut static
		{
			ComandaCafea c;
			Assert::AreNotEqual(c.BaseClass::timpMaximAsteptare, c.timpMaximAsteptare,
				L"Campul timpMaximAsteptare nu este corect definit");
			Assert::AreNotEqual(c.timpMaximAsteptare, -75,
				L"Campul timpMaximAsteptare nu este corect definit/initializat");
			Assert::AreEqual(c.timpMaximAsteptare, 10,
				L"Campul timpMaximAsteptare nu este initializat cu 10");
		}

		TEST_METHOD(testC_05puncte) // Constructor default
		{
			int nr = ComandaCafea::timpMaximAsteptare;
			ComandaCafea c;
			Assert::AreEqual(strcmp(c.denumireProdus, "Necunoscut"), 0,
				L"Constructorul default nu initializeaza denumireProdus cu valoarea specificata");
			Assert::AreEqual(c.timpDeAsteptare, 2,
				L"Constructorul default nu initializeaza timpDeAsteptare cu valoarea specificata");
			Assert::IsTrue(fabs(c.pret - 0) < 0.1,
				L"Constructorul default nu initializeaza pret cu valoarea specificata");
			Assert::AreEqual((int)c.tipComanda, 5,
				L"Constructorul default nu initializeaza tipComanda cu toStay");
		}

		TEST_METHOD(testD_05puncte) // Constructor cu parametri
		{
			const char* den = "Latte";
			ComandaCafea c(den, 5, 12.5, 10);
			Assert::AreEqual(strcmp(c.denumireProdus, "Latte"), 0,
				L"Constructorul cu parametri nu initializeaza denumireProdus cu valoarea specificata");
			Assert::IsFalse(c.denumireProdus == den,
				L"Constructorul cu parametri nu face deep copy pentru denumireProdus");
			Assert::AreEqual(c.timpDeAsteptare, 5,
				L"Constructorul cu parametri nu initializeaza timpDeAsteptare cu valoarea specificata");
			Assert::IsTrue(fabs(c.pret - 12.5) < 0.1,
				L"Constructorul cu parametri nu initializeaza pret cu valoarea specificata");
			Assert::AreEqual((int)c.tipComanda, 10,
				L"Constructorul cu parametri nu initializeaza tipComanda cu valoarea (toGo) specificata");

			const char* den2 = "Espresso";
			ComandaCafea c2(den2, 3, 8.0, 5);
			Assert::AreEqual(strcmp(c2.denumireProdus, "Espresso"), 0,
				L"Constructorul cu parametri nu initializeaza denumireProdus cu valoarea specificata");
			Assert::IsFalse(c2.denumireProdus == den2,
				L"Constructorul cu parametri nu face deep copy pentru denumireProdus");
			Assert::AreEqual(c2.timpDeAsteptare, 3,
				L"Constructorul cu parametri nu initializeaza timpDeAsteptare cu valoarea specificata");
			Assert::IsTrue(fabs(c2.pret - 8.0) < 0.1,
				L"Constructorul cu parametri nu initializeaza pret cu valoarea specificata");
			Assert::AreEqual((int)c2.tipComanda, 5,
				L"Constructorul cu parametri nu initializeaza tipComanda cu valoarea (toStay) specificata");
		}

		TEST_METHOD(testE_05puncte) // Getteri
		{
			ComandaCafea c("Cappuccino", 4, 10.0, 5);
			double val = c.getPret();
			Assert::IsTrue(fabs(val - 10.0) < 0.1,
				L"getPret nu returneaza corect pretul");

			string s = c.getDenumireProdus();
			Assert::AreEqual(s, string("Cappuccino"),
				L"getDenumireProdus nu returneaza denumirea corecta");
		}

		TEST_METHOD(testF_05puncte) // Setter cu validare
		{
			ComandaCafea c("Mocha", 5, 14.0, 10);
			c.setTimpDeAsteptare(7);
			Assert::AreEqual(c.timpDeAsteptare, 7,
				L"setTimpDeAsteptare nu modifica valoarea corect (caz valid)");

			c.setTimpDeAsteptare(10);
			Assert::AreEqual(c.timpDeAsteptare, 10,
				L"setTimpDeAsteptare nu modifica valoarea corect (caz limita <= timpMaximAsteptare)");

			c.setTimpDeAsteptare(-5);
			Assert::AreEqual(c.timpDeAsteptare, 10,
				L"setTimpDeAsteptare nu valideaza valoarea sa fie strict pozitiva");

			c.setTimpDeAsteptare(0);
			Assert::AreEqual(c.timpDeAsteptare, 10,
				L"setTimpDeAsteptare nu valideaza valoarea sa fie strict pozitiva");

			c.setTimpDeAsteptare(11);
			Assert::AreEqual(c.timpDeAsteptare, 10,
				L"setTimpDeAsteptare nu valideaza valoarea sa fie <= timpMaximAsteptare");
		}

		TEST_METHOD(testG_05puncte) // Constructor de copiere
		{
			const char* den = "Americano";
			ComandaCafea c1(den, 3, 9.0, 5);

			ComandaCafea c2 = c1;

			Assert::AreEqual(strcmp(c1.denumireProdus, c2.denumireProdus), 0,
				L"Constructorul de copiere nu copiaza corect denumireProdus");
			Assert::IsFalse(c1.denumireProdus == c2.denumireProdus,
				L"Constructorul de copiere nu face deep copy pentru denumireProdus");
			Assert::AreEqual(c1.timpDeAsteptare, c2.timpDeAsteptare,
				L"Constructorul de copiere nu copiaza corect timpDeAsteptare");
			Assert::IsTrue(fabs(c1.pret - c2.pret) < 0.1,
				L"Constructorul de copiere nu copiaza corect pret");
			Assert::IsTrue(c1.tipComanda == c2.tipComanda,
				L"Constructorul de copiere nu copiaza corect tipComanda");
		}

		TEST_METHOD(testH_05puncte) // Destructor
		{
			const char* den = "Flat White";
			ComandaCafea* p = new ComandaCafea(den, 4, 11.5, 5);
			char* x = p->denumireProdus;
			delete p;
			Assert::IsTrue(p->denumireProdus != x,
				L"Destructorul nu sterge zona de memorie alocata dinamic");
			Assert::IsFalse(x[0] == 'F',
				L"Destructorul nu sterge zona de memorie alocata dinamic");
		}

		TEST_METHOD(testI_1punct) // Operator =
		{
			ComandaCafea c1("Frappe", 6, 15.0, 10);
			ComandaCafea c2("Iced Coffee", 4, 13.0, 5);

			char* vector = c2.denumireProdus;

			c2 = c1;

			Assert::AreEqual(strcmp(c1.denumireProdus, c2.denumireProdus), 0,
				L"Operator= nu copiaza corect denumireProdus");
			Assert::IsFalse(c1.denumireProdus == c2.denumireProdus,
				L"Operator= nu face deep copy pentru denumireProdus");
			Assert::AreEqual(c1.timpDeAsteptare, c2.timpDeAsteptare,
				L"Operator= nu copiaza corect timpDeAsteptare");
			Assert::IsTrue(fabs(c1.pret - c2.pret) < 0.1,
				L"Operator= nu copiaza corect pret");
			Assert::IsTrue(c1.tipComanda == c2.tipComanda,
				L"Operator= nu copiaza corect tipComanda");
			Assert::IsTrue(vector[0] != 'I',
				L"Operator= creeaza memory leak");

			c1 = c1;
			Assert::IsTrue(c1.denumireProdus[0] == 'F',
				L"Operator= nu evita auto-asignarea");
		}

		TEST_METHOD(testJ_1punct) // Metoda logica
		{
			// Test toStay (70% din 10 = 7)
			ComandaCafea c1("Latte", 5, 12.5, 5); // tipComanda = toStay
			c1.timpMaximAsteptare = 10;
			int result = c1.timpAsteptareOptim();
			Assert::AreEqual(result, 7,
				L"Metoda timpAsteptareOptim nu functioneaza corect pentru toStay");

			// Test toGo (60% din 10 = 6)
			ComandaCafea c2("Espresso", 3, 8.0, 10); // tipComanda = toGo
			c2.timpMaximAsteptare = 10;
			result = c2.timpAsteptareOptim();
			Assert::AreEqual(result, 6,
				L"Metoda timpAsteptareOptim nu functioneaza corect pentru toGo");
		}

		TEST_METHOD(testK_1punct) // Metoda statica
		{
			ComandaCafea c1("Latte", 5, 10.0, 5);
			ComandaCafea c2("Espresso", 3, 8.0, 10);
			ComandaCafea c3("Cappuccino", 4, 12.0, 5);

			ComandaCafea comenzi[] = { c1, c2, c3 };
			// (10.0 + 8.0 + 12.0) / 3 = 30.0 / 3 = 10.0
			double rezultat = ComandaCafea::pretMediuCafea(comenzi, 3);
			Assert::IsTrue(fabs(rezultat - 10.0) < 0.1,
				L"Metoda pretMediuCafea nu functioneaza corect");

			comenzi[1].pret = 11.0;
			// (10.0 + 11.0 + 12.0) / 3 = 33.0 / 3 = 11.0
			rezultat = ComandaCafea::pretMediuCafea(comenzi, 3);
			Assert::IsTrue(fabs(rezultat - 11.0) < 0.1,
				L"Metoda pretMediuCafea nu functioneaza corect");
		}

		TEST_METHOD(testL_1punct) // Operator cast
		{
			ComandaCafea c1("Latte", 5, 12.5, 5);
			ComandaCafea c2("Espresso", 3, 8.0, 10);
			string s1 = (string)c1;
			string s2 = (string)c2;

			Assert::AreEqual(s1, (string)"Latte",
				L"Operatorul de cast la string nu functioneaza corect");
			Assert::AreEqual(s2, (string)"Espresso",
				L"Operatorul de cast la string nu functioneaza corect");
		}

		TEST_METHOD(testM_1punct) // Operator <
		{
			ComandaCafea c1, c2, c3;
			c1.pret = 10.0;
			c2.pret = 20.0;
			c3.pret = 10.0;

			Assert::IsTrue(c1 < c2,
				L"Operatorul < nu functioneaza corect (10 < 20)");
			Assert::IsFalse(c2 < c3,
				L"Operatorul < nu functioneaza corect (20 < 10)");
			Assert::IsFalse(c1 < c3,
				L"Operatorul < nu functioneaza corect (caz egalitate 10 < 10)");
		}
	};
}
