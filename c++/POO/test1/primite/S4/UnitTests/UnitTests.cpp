#include "CppUnitTest.h"
#include <math.h>
#include <string>
#define private public
#include "..//OOP_Test/Subiect4.cpp"
#undef private

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

namespace UnitTests
{
	TEST_CLASS(TesteUnitare)
	{
	public:

		TEST_METHOD(testA_05puncte)
		{
			BiletTransportComun b;
			b.BaseClass::titular = new char[5];
			strcpy_s(b.BaseClass::titular, 5, "ceva");
			b.titular = new char[6];
			strcpy_s(b.titular, 6, "abcde");
			Assert::AreNotEqual(b.BaseClass::titular, b.titular,
				L"Campul titular nu este corect definit");

			b.BaseClass::validat = true;
			b.validat = false;
			Assert::AreNotEqual(b.BaseClass::validat, b.validat,
				L"Campul validat nu este corect definit");

			b.BaseClass::pret = 75.5;
			b.pret = 20.3;
			Assert::IsFalse(fabs(b.BaseClass::pret - b.pret) < 0.01,
				L"Campul pret nu este corect definit");

			b.BaseClass::tipBilet = -5;
			Assert::AreNotEqual(b.BaseClass::tipBilet, (int)b.tipBilet,
				L"Campul tipBilet nu este corect definit");
			Assert::AreEqual((int)b.tipBilet, 1,
				L"Campul tipBilet nu este corect initializat (unaCalatorie)");
		}

		TEST_METHOD(testB_05puncte) // Atribut special (const)
		{
			BiletTransportComun b;
			Assert::AreNotEqual(b.BaseClass::serieUnica, b.serieUnica,
				L"Campul serieUnica nu este corect definit");
			Assert::AreEqual(b.serieUnica, 1,
				L"Campul serieUnica nu este initializat cu 1");
			Assert::IsTrue(is_const<decltype(b.serieUnica)>::value,
				L"Campul serieUnica nu este constant (const)");
		}

		TEST_METHOD(testC_05puncte) // Constructor default
		{
			BiletTransportComun b;
			Assert::AreEqual(strcmp(b.titular, "Anonim"), 0,
				L"Constructorul default nu initializeaza titular cu valoarea specificata");
			Assert::IsFalse(b.validat,
				L"Constructorul default nu initializeaza validat cu valoarea specificata (false)");
			Assert::IsTrue(fabs(b.pret - 0) < 0.1,
				L"Constructorul default nu initializeaza pret cu valoarea specificata (0)");
			Assert::AreEqual((int)b.tipBilet, 1,
				L"Constructorul default nu initializeaza tipBilet cu unaCalatorie");
		}

		TEST_METHOD(testD_05puncte) // Constructor cu parametri
		{
			const char* t = "Popescu Ion";
			BiletTransportComun b(t, true, 80.0, 10);
			Assert::AreEqual(strcmp(b.titular, "Popescu Ion"), 0,
				L"Constructorul cu parametri nu initializeaza titular cu valoarea specificata");
			Assert::IsFalse(b.titular == t,
				L"Constructorul cu parametri nu face deep copy pentru titular");
			Assert::IsTrue(b.validat,
				L"Constructorul cu parametri nu initializeaza validat cu valoarea specificata");
			Assert::IsTrue(fabs(b.pret - 80.0) < 0.1,
				L"Constructorul cu parametri nu initializeaza pret cu valoarea specificata");
			Assert::AreEqual((int)b.tipBilet, 10,
				L"Constructorul cu parametri nu initializeaza tipBilet cu valoarea (abonamentLunar) specificata");

			const char* t2 = "Ana Maria";
			BiletTransportComun b2(t2, false, 3.0, 1);
			Assert::AreEqual(strcmp(b2.titular, "Ana Maria"), 0,
				L"Constructorul cu parametri nu initializeaza titular cu valoarea specificata");
			Assert::IsFalse(b2.titular == t2,
				L"Constructorul cu parametri nu face deep copy pentru titular");
			Assert::IsFalse(b2.validat,
				L"Constructorul cu parametri nu initializeaza validat cu valoarea specificata");
			Assert::IsTrue(fabs(b2.pret - 3.0) < 0.1,
				L"Constructorul cu parametri nu initializeaza pret cu valoarea specificata");
			Assert::AreEqual((int)b2.tipBilet, 1,
				L"Constructorul cu parametri nu initializeaza tipBilet cu valoarea (unaCalatorie) specificata");
		}

		TEST_METHOD(testE_05puncte) // Getteri
		{
			BiletTransportComun b("Test Titular", true, 10.0, 1);

			int serie = b.getSerieUnica();
			Assert::AreEqual(serie, 1, L"getSerieUnica nu returneaza valoarea corecta");

			char* titlu = b.getTitular();
			Assert::AreEqual(strcmp(titlu, "Test Titular"), 0,
				L"getTitular nu returneaza denumirea corecta");
			Assert::IsFalse(titlu == b.titular,
				L"getTitular nu returneaza un deep copy");
			delete[] titlu;
		}

		TEST_METHOD(testF_05puncte) // Setter
		{
			BiletTransportComun b; // validat e false
			b.setValidat(true);
			Assert::IsTrue(b.validat,
				L"setValidat nu modifica valoarea corect (din false in true)");

			b.setValidat(false);
			Assert::IsFalse(b.validat,
				L"setValidat nu modifica valoarea corect (din true in false)");
		}

		TEST_METHOD(testG_05puncte) // Constructor de copiere
		{
			const char* t = "Ionescu Vasile";
			BiletTransportComun b1(t, true, 500.0, 100);

			BiletTransportComun b2 = b1;

			Assert::AreEqual(strcmp(b1.titular, b2.titular), 0,
				L"Constructorul de copiere nu copiaza corect titular");
			Assert::IsFalse(b1.titular == b2.titular,
				L"Constructorul de copiere nu face deep copy pentru titular");
			Assert::AreEqual(b1.validat, b2.validat,
				L"Constructorul de copiere nu copiaza corect validat");
			Assert::IsTrue(fabs(b1.pret - b2.pret) < 0.1,
				L"Constructorul de copiere nu copiaza corect pret");
			Assert::IsTrue(b1.tipBilet == b2.tipBilet,
				L"Constructorul de copiere nu copiaza corect tipBilet");
			Assert::AreEqual(b1.serieUnica, b2.serieUnica,
				L"Constructorul de copiere nu copiaza corect serieUnica");
		}

		TEST_METHOD(testH_05puncte) // Destructor
		{
			const char* t = "Persoana De Sters";
			BiletTransportComun* p = new BiletTransportComun(t, false, 0, 1);
			char* x = p->titular;
			delete p;
			Assert::IsTrue(p->titular != x,
				L"Destructorul nu sterge zona de memorie alocata dinamic");
			Assert::IsFalse(x[0] == 'P',
				L"Destructorul nu sterge zona de memorie alocata dinamic");
		}

		TEST_METHOD(testI_1punct) // Operator =
		{
			BiletTransportComun b1("Sursa", true, 100.0, 10);
			BiletTransportComun b2("Destinatie", false, 5.0, 1);

			char* vector = b2.titular;

			b2 = b1;

			Assert::AreEqual(strcmp(b1.titular, b2.titular), 0,
				L"Operator= nu copiaza corect titular");
			Assert::IsFalse(b1.titular == b2.titular,
				L"Operator= nu face deep copy pentru titular");
			Assert::AreEqual(b1.validat, b2.validat,
				L"Operator= nu copiaza corect validat");
			Assert::IsTrue(fabs(b1.pret - b2.pret) < 0.1,
				L"Operator= nu copiaza corect pret");
			Assert::IsTrue(b1.tipBilet == b2.tipBilet,
				L"Operator= nu copiaza corect tipBilet");
			Assert::IsTrue(vector[0] != 'D',
				L"Operator= creeaza memory leak");

			b1 = b1;
			Assert::IsTrue(b1.titular[0] == 'S',
				L"Operator= nu evita auto-asignarea");
			// Operator= nu trebuie sa copieze campul const serieUnica
		}

		TEST_METHOD(testJ_1punct) // Metoda logica
		{
			BiletTransportComun b;

			// Test 1: unaCalatorie, validat = true
			b.tipBilet = (TipBilet)1;
			b.setValidat(true);
			Assert::IsTrue(b.controlBilet(), L"Metoda controlBilet() esueaza (unaCalatorie, validat)");

			// Test 2: unaCalatorie, validat = false
			b.tipBilet = (TipBilet)1;
			b.setValidat(false);
			Assert::IsFalse(b.controlBilet(), L"Metoda controlBilet() esueaza (unaCalatorie, nevalidat)");

			// Test 3: abonamentLunar, validat = false
			b.tipBilet = (TipBilet)10;
			b.setValidat(false);
			Assert::IsTrue(b.controlBilet(), L"Metoda controlBilet() esueaza (abonamentLunar, nevalidat)");

			// Test 4: abonamentAnual, validat = false
			b.tipBilet = (TipBilet)100;
			b.setValidat(false);
			Assert::IsTrue(b.controlBilet(), L"Metoda controlBilet() esueaza (abonamentAnual, nevalidat)");

			// Test 5: abonamentAnual, validat = true
			b.tipBilet = (TipBilet)100;
			b.setValidat(true);
			Assert::IsTrue(b.controlBilet(), L"Metoda controlBilet() esueaza (abonamentAnual, validat)");
		}

		TEST_METHOD(testK_1punct) // Metoda statica
		{
			BiletTransportComun b1, b2, b3, b4;

			// Contravenient (Bilet unic, nevalidat)
			b1.tipBilet = (TipBilet)1;
			b1.setValidat(false);

			// OK (Bilet unic, validat)
			b2.tipBilet = (TipBilet)1;
			b2.setValidat(true);

			// OK (Abonament, nevalidat)
			b3.tipBilet = (TipBilet)10;
			b3.setValidat(false);

			// Contravenient (Bilet unic, nevalidat)
			b4.tipBilet = (TipBilet)1;
			b4.setValidat(false);

			BiletTransportComun bilete[] = { b1, b2, b3, b4 };
			int rezultat = BiletTransportComun::numarContravenienti(bilete, 4);
			Assert::AreEqual(rezultat, 2,
				L"Metoda numarContravenienti nu returneaza numarul corect de bilete neconforme");

			// Validam si biletul 4 (acum 1 singur contravenient)
			bilete[3].setValidat(true);
			rezultat = BiletTransportComun::numarContravenienti(bilete, 4);
			Assert::AreEqual(rezultat, 1,
				L"Metoda numarContravenienti nu functioneaza corect dupa modificari");
		}

		TEST_METHOD(testL_1punct) // Operator !
		{
			BiletTransportComun b1;

			b1.setValidat(true);
			Assert::IsTrue(!b1,
				L"Operatorul ! nu returneaza true pentru bilet validat");

			b1.setValidat(false);
			Assert::IsFalse(!b1,
				L"Operatorul ! nu returneaza false pentru bilet nevalidat");
		}

		TEST_METHOD(testM_1punct) // Operator ==
		{
			BiletTransportComun b1, b2;

			// Initial sunt egale (constructor default)
			Assert::IsTrue(b1 == b2,
				L"Operatorul == nu functioneaza corect (caz initial egal)");

			// Modificam pret
			b1.pret = 10.0;
			Assert::IsFalse(b1 == b2,
				L"Operatorul == nu functioneaza corect (diferenta pret)");
			b2.pret = 10.0;
			Assert::IsTrue(b1 == b2, L"Operatorul == nu functioneaza corect");

			// Modificam validat
			b1.setValidat(true);
			Assert::IsFalse(b1 == b2,
				L"Operatorul == nu functioneaza corect (diferenta validat)");
			b2.setValidat(true);
			Assert::IsTrue(b1 == b2, L"Operatorul == nu functioneaza corect");

			// Modificam tipBilet
			b1.tipBilet = (TipBilet)10;
			Assert::IsFalse(b1 == b2,
				L"Operatorul == nu functioneaza corect (diferenta tipBilet)");
			b2.tipBilet = (TipBilet)10;
			Assert::IsTrue(b1 == b2, L"Operatorul == nu functioneaza corect");

			// Modificam titular
			delete[] b1.titular;
			b1.titular = new char[strlen("Test") + 1];
			strcpy(b1.titular, "Test");
			Assert::IsFalse(b1 == b2,
				L"Operatorul == nu functioneaza corect (diferenta titular)");
			delete[] b2.titular;
			b2.titular = new char[strlen("Test") + 1];
			strcpy(b2.titular, "Test");
			Assert::IsTrue(b1 == b2, L"Operatorul == nu functioneaza corect");

			// serieUnica (const) nu trebuie comparata
			// Daca s-ar putea modifica, testul ar fi:
			// b1.serieUnica = 10; b2.serieUnica = 20;
			// Assert::IsTrue(b1 == b2);
		}
	};
}