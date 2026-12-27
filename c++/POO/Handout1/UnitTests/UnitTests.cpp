#include "CppUnitTest.h"
#include "../Lab1_handout/Source.cpp"

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

namespace UnitTests
{
	TEST_CLASS(TesteUnitare)
	{
	public:

		TEST_METHOD(_01TestareSoldFinal)
		{
			long rezultat = calculeaza_sold_final(1000, 250, 400);
			Assert::IsTrue(850 == rezultat, L"Functia nu calculeaza corect soldul final\r\nThe function does not compute the final balance correctly");

			long rezultat2 = calculeaza_sold_final(500, 0, 700);
			Assert::IsTrue(-200 == rezultat2, L"Functia nu calculeaza corect un sold negativ\r\nThe function does not compute a negative balance correctly");
		}

		TEST_METHOD(_02TestarePointerNull)
		{
			double* rezultat = cauta_cont_inexistent();
			Assert::IsTrue(nullptr == rezultat, L"Functia nu returneaza un pointer NULL\r\nThe function does not return a NULL pointer");
		}

		TEST_METHOD(_03TestareAdresaDobanda)
		{
			float* rezultat = adresa_dobanda_anuala();
			Assert::IsTrue(&dobanda_anuala == rezultat, L"Functia nu returneaza adresa variabilei dobanda_anuala\r\nThe function does not return the address of dobanda_anuala");
		}

		TEST_METHOD(_04TestareAplicareComision)
		{
			double sold = 1000.75;
			double rezultat = aplica_comision(&sold);
			Assert::IsTrue(998.25 == rezultat, L"Functia nu returneaza soldul dupa aplicarea comisionului\r\nThe function does not return the balance after the fee");
			Assert::IsTrue(998.25 == sold, L"Functia nu modifica soldul de la adresa primita\r\nThe function does not modify the balance at the given address");
		}

		TEST_METHOD(_05TestareAdresaContPesteTrei)
		{
			int id_conturi[] = { 1001, 1002, 1003, 1004, 1005 };

			int* rezultat = adresa_cont_peste_trei(&id_conturi[0]);
			Assert::IsTrue(&id_conturi[3] == rezultat, L"Functia nu returneaza adresa contului aflat cu 3 pozitii mai departe\r\nThe function does not return the address 3 positions ahead");

			int* rezultat2 = adresa_cont_peste_trei(&id_conturi[1]);
			Assert::IsTrue(&id_conturi[4] == rezultat2, L"Functia nu returneaza adresa contului aflat cu 3 pozitii mai departe\r\nThe function does not return the address 3 positions ahead");
		}

		TEST_METHOD(_06TestareTranzactieAnterioara)
		{
			long istoric[] = { 100, -50, 200, -75, 300 };

			long rezultat = valoare_tranzactie_anterioara(&istoric[4]);
			Assert::IsTrue(-50 == rezultat, L"Functia nu returneaza valoarea tranzactiei cerute\r\nThe function does not return the correct transaction value");

			long rezultat2 = valoare_tranzactie_anterioara(&istoric[3]);
			Assert::IsTrue(100 == rezultat2, L"Functia nu returneaza valoarea tranzactiei cerute\r\nThe function does not return the correct transaction value");
		}

		TEST_METHOD(_07TestareDistantaSolduri)
		{
			double solduri[10] = { 0 };
			double* p = &solduri[2];
			double* q = &solduri[8];
			int rezultat = distanta_intre_solduri(q, p);
			Assert::IsTrue(6 == rezultat, L"Functia nu returneaza corect distanta dintre pointeri\r\nThe function does not return the correct pointer difference");
		}

		TEST_METHOD(_08TestareDistantaSolduriOrdineInversa)
		{
			double solduri[10] = { 0 };
			double* p = &solduri[2];
			double* q = &solduri[8];
			int rezultat = distanta_intre_solduri(p, q);
			Assert::IsTrue(6 == rezultat, L"Functia nu returneaza un rezultat pozitiv pentru ordinea inversa\r\nThe function does not return a positive result for reversed order");

			int rezultat2 = distanta_intre_solduri(p, p);
			Assert::IsTrue(0 == rezultat2, L"Distanta dintre acelasi pointer trebuie sa fie 0\r\nThe distance between the same pointer must be 0");
		}

		TEST_METHOD(_09TestareInchidereCont)
		{
			int sold = 500;
			int* cont = &sold;
			int** card = &cont;
			int rezultat = inchide_cont(card);
			Assert::IsTrue(500 == rezultat, L"Functia nu returneaza soldul existent\r\nThe function does not return the existing balance");
			Assert::IsTrue(0 == sold, L"Functia nu seteaza soldul la 0\r\nThe function does not set the balance to 0");
		}

		TEST_METHOD(_10TestareSoldGeneric)
		{
			int sold_intreg = 750;
			int* p = &sold_intreg;
			int** q = &p;
			double rezultat = citeste_sold_generic((void**)q, 'I');
			Assert::IsTrue(750.0 == rezultat, L"Functia nu functioneaza pentru int\r\nThe function does not work for int");
			Assert::IsTrue(750 == sold_intreg, L"Functia nu trebuie sa modifice soldul\r\nThe function must not modify the balance");

			double sold_zecimal = 1234.5;
			double* w = &sold_zecimal;
			double** z = &w;
			double rezultat2 = citeste_sold_generic((void**)z, 'D');
			Assert::IsTrue(1234.5 == rezultat2, L"Functia nu functioneaza pentru double\r\nThe function does not work for double");

			double rezultat3 = citeste_sold_generic((void**)z, 'X');
			Assert::IsTrue(-1.0 == rezultat3, L"Functia nu returneaza -1 pentru un tip necunoscut\r\nThe function does not return -1 for an unknown type");
		}
	};
}