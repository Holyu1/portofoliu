#include "CppUnitTest.h"
#include <cmath>
#include <cstring>
#include "../Handout3/Source.cpp"

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

namespace UnitTests
{
	namespace Utilitare
	{
		bool aproapeEgal(double a, double b)
		{
			return fabs(a - b) < 0.01;
		}
	}

	TEST_CLASS(TesteUnitare)
	{
	public:

		TEST_METHOD(_01TestareRotireLocuriParcare)
		{
			int x = 1;
			int y = 2;
			int z = 3;
			rotire_locuri_parcare(x, y, z);
			Assert::IsTrue(x == 2, L"Functia de rotire nu modifica corect primul loc");
			Assert::IsTrue(y == 3, L"Functia de rotire nu modifica corect al doilea loc");
			Assert::IsTrue(z == 1, L"Functia de rotire nu modifica corect al treilea loc");

			rotire_locuri_parcare(x, y, z);
			Assert::IsTrue(x == 3 && y == 1 && z == 2, L"Functia de rotire nu functioneaza corect la un al doilea apel");
		}

		TEST_METHOD(_02TestareDeterminareCombustibil)
		{
			tipCombustibil rezultat = determinare_combustibil("benzina");
			Assert::IsTrue(rezultat == 10, L"Functia nu returneaza valoarea corecta pentru benzina");
			rezultat = determinare_combustibil("motorina");
			Assert::IsTrue(rezultat == 20, L"Functia nu returneaza valoarea corecta pentru motorina");
			rezultat = determinare_combustibil("electric");
			Assert::IsTrue(rezultat == 30, L"Functia nu returneaza valoarea corecta pentru electric");
			rezultat = determinare_combustibil("hibrid");
			Assert::IsTrue(rezultat == 40, L"Functia nu returneaza valoarea corecta pentru hibrid");
			rezultat = determinare_combustibil("GPL");
			Assert::IsTrue(rezultat == 0, L"Functia nu returneaza necunoscut pentru un tip necunoscut");
			rezultat = determinare_combustibil("");
			Assert::IsTrue(rezultat == 0, L"Functia nu returneaza necunoscut pentru un string vid");
		}

		TEST_METHOD(_03TestareConstructorImplicit)
		{
			Autoturism a;
			Assert::IsTrue(a.marca == "Necunoscuta", L"Constructorul nu initializeaza corect marca");
			Assert::IsTrue(a.model == "Necunoscut", L"Constructorul nu initializeaza corect modelul");
			Assert::IsTrue(a.putere == 100, L"Constructorul nu initializeaza corect puterea");
			Assert::IsTrue(a.anFabricatie == 2010, L"Constructorul nu initializeaza corect anul de fabricatie");
			Assert::IsTrue(Utilitare::aproapeEgal(a.pret, 15000), L"Constructorul nu initializeaza corect pretul");
		}

		TEST_METHOD(_04TestareConstructorCuParametri)
		{
			Autoturism a("Dacia", "Logan", 90, 2020);
			Assert::IsTrue(a.marca == "Dacia", L"Constructorul nu initializeaza corect marca");
			Assert::IsTrue(a.model == "Logan", L"Constructorul nu initializeaza corect modelul");
			Assert::IsTrue(a.putere == 90, L"Constructorul nu initializeaza corect puterea");
			Assert::IsTrue(a.anFabricatie == 2020, L"Constructorul nu initializeaza corect anul de fabricatie");
			Assert::IsTrue(Utilitare::aproapeEgal(a.pret, 14500), L"Constructorul nu calculeaza corect pretul");

			Autoturism b("Ford", "Puma", -5, 2021);
			Assert::IsTrue(b.putere == 0, L"Constructorul nu seteaza puterea la 0 pentru o valoare negativa");
			Assert::IsTrue(Utilitare::aproapeEgal(b.pret, 10000), L"Constructorul nu calculeaza pretul cu puterea validata");
		}

		TEST_METHOD(_05TestareMetodaAplicaDiscount)
		{
			Autoturism a;
			a.pret = 12000;
			a.aplicaDiscount(4);
			Assert::IsTrue(Utilitare::aproapeEgal(a.pret, 12000), L"Metoda aplicaDiscount accepta valori mai mici de 5");
			a.aplicaDiscount(41);
			Assert::IsTrue(Utilitare::aproapeEgal(a.pret, 12000), L"Metoda aplicaDiscount accepta valori mai mari de 40");
			a.aplicaDiscount(40);
			Assert::IsTrue(Utilitare::aproapeEgal(a.pret, 7200), L"Metoda nu aplica corect discountul de 40%");
			a.aplicaDiscount(5);
			Assert::IsTrue(Utilitare::aproapeEgal(a.pret, 6840), L"Metoda nu aplica corect un al doilea discount, la pretul curent");
		}

		TEST_METHOD(_06TestareDestructor)
		{
			numarAutoturismeCasate = 0;
			{
				Autoturism a;
				Autoturism b("Dacia", "Spring", 45, 2023);
			}
			Assert::IsTrue(numarAutoturismeCasate == 2, L"Destructorul nu incrementeaza corect numarAutoturismeCasate");

			Autoturism* pa = new Autoturism();
			delete pa;
			Assert::IsTrue(numarAutoturismeCasate == 3, L"Destructorul nu este apelat la dezalocarea unui obiect alocat dinamic");
		}

		TEST_METHOD(_07TestareNumarInmatriculare)
		{
			Autoturism a;
			char* rezultat = a.obtineNumarInmatriculare();
			Assert::IsTrue(rezultat != nullptr, L"Metoda obtineNumarInmatriculare returneaza nullptr");
			Assert::IsTrue(strcmp(rezultat, "") == 0, L"Constructorul implicit nu initializeaza numarul cu sirul vid");

			Autoturism b("Dacia", "Logan", 90, 2020);
			rezultat = b.obtineNumarInmatriculare();
			Assert::IsTrue(rezultat != nullptr && strcmp(rezultat, "") == 0, L"Constructorul cu parametri nu initializeaza numarul cu sirul vid");

			char numar[] = "B101ABC";
			a.seteazaNumarInmatriculare(numar);
			numar[0] = 'X';
			rezultat = a.obtineNumarInmatriculare();
			Assert::IsTrue(rezultat != nullptr && strcmp(rezultat, "B101ABC") == 0, L"Metodele nu prelucreaza corect numarul de inmatriculare");

			a.seteazaNumarInmatriculare("B 123 ABC");
			rezultat = a.obtineNumarInmatriculare();
			Assert::IsTrue(rezultat != nullptr && strcmp(rezultat, "B 123 ABC") == 0, L"Metoda nu accepta un numar de exact 9 caractere");

			a.seteazaNumarInmatriculare("B 1234 ABCD");
			rezultat = a.obtineNumarInmatriculare();
			Assert::IsTrue(rezultat != nullptr && strcmp(rezultat, "B 123 ABC") == 0, L"Metoda accepta un numar mai lung de 9 caractere");

			a.seteazaNumarInmatriculare(nullptr);
			rezultat = a.obtineNumarInmatriculare();
			Assert::IsTrue(rezultat != nullptr && strcmp(rezultat, "B 123 ABC") == 0, L"Metoda nu trateaza corect valoarea nullptr");
		}

		TEST_METHOD(_08TestareValoareFlotaMarca)
		{
			Autoturism masini[4];
			masini[0].marca = "Dacia"; masini[0].pret = 1111.5;
			masini[1].marca = "Ford";  masini[1].pret = 2222.5;
			masini[2].marca = "Dacia"; masini[2].pret = 3333.4;
			masini[3].marca = "BMW";   masini[3].pret = 9999.9;

			double rezultat = valoare_flota_marca(masini, 4, "Dacia");
			Assert::IsTrue(Utilitare::aproapeEgal(rezultat, 4444.9), L"Functia nu returneaza corect valoarea masinilor unei marci");

			rezultat = valoare_flota_marca(masini, 4, "BMW");
			Assert::IsTrue(Utilitare::aproapeEgal(rezultat, 9999.9), L"Functia nu ia in calcul ultima masina din flota");

			rezultat = valoare_flota_marca(masini, 4, "Audi");
			Assert::IsTrue(Utilitare::aproapeEgal(rezultat, 0), L"Functia nu returneaza 0 pentru o marca inexistenta in flota");

			rezultat = valoare_flota_marca(masini, 0, "Dacia");
			Assert::IsTrue(Utilitare::aproapeEgal(rezultat, 0), L"Functia nu returneaza 0 pentru o flota fara masini");
		}

		TEST_METHOD(_09TestareCeaMaiPuternicaMasina)
		{
			Autoturism a1, a2, a3, a4;
			a1.putere = 150;
			a2.putere = 210;
			a3.putere = 210;
			a4.putere = 90;
			Autoturism** vector = new Autoturism * [5];
			vector[0] = nullptr; vector[1] = &a1; vector[2] = &a2; vector[3] = &a3; vector[4] = &a4;

			Autoturism* rezultat = cea_mai_puternica_masina(vector, 5);
			Assert::IsTrue(rezultat == &a2, L"Functia nu returneaza adresa celei mai puternice masini (prima, in caz de egalitate)");

			for (int i = 0; i < 5; i++)
			{
				vector[i] = nullptr;
			}
			Assert::IsTrue(cea_mai_puternica_masina(vector, 5) == nullptr, L"Functia nu returneaza nullptr pentru un vector fara masini");
			Assert::IsTrue(cea_mai_puternica_masina(nullptr, 5) == nullptr, L"Functia nu returneaza nullptr pentru un vector nullptr");
			Assert::IsTrue(cea_mai_puternica_masina(vector, 0) == nullptr, L"Functia nu returneaza nullptr pentru dimensiunea 0");

			delete[] vector;
		}

		TEST_METHOD(_10TestareHartaParcare)
		{
			Autoturism a1, a2, a3, a4, a5;
			a1.putere = 200;
			a2.putere = 180;
			a3.putere = 320;
			a4.putere = 150;
			a5.putere = 90;
			Autoturism*** parcare = new Autoturism * *[2];
			for (int i = 0; i < 2; i++)
			{
				parcare[i] = new Autoturism * [4];
			}
			parcare[0][0] = &a1;    parcare[0][1] = nullptr; parcare[0][2] = &a2;    parcare[0][3] = &a3;
			parcare[1][0] = nullptr; parcare[1][1] = &a4;    parcare[1][2] = nullptr; parcare[1][3] = &a5;

			int** rezultat = harta_parcare(parcare, 2, 4);
			Assert::IsTrue(rezultat != nullptr, L"Functia returneaza nullptr pentru o parcare valida");

			int asteptat[2][4] = { { 200, -1, 180, 320 },
								   { -1, 150,  -1,  90 } };
			for (int i = 0; i < 2; i++)
			{
				for (int j = 0; j < 4; j++)
				{
					Assert::IsTrue(rezultat[i][j] == asteptat[i][j], L"Matricea returnata nu are valorile corecte");
				}
			}

			for (int i = 0; i < 2; i++)
			{
				delete[] rezultat[i];
			}
			delete[] rezultat;

			Assert::IsTrue(harta_parcare(nullptr, 2, 4) == nullptr, L"Functia nu returneaza nullptr pentru o parcare nullptr");
			Assert::IsTrue(harta_parcare(parcare, 0, 4) == nullptr, L"Functia nu returneaza nullptr pentru dimensiuni invalide");

			for (int i = 0; i < 2; i++)
			{
				delete[] parcare[i];
			}
			delete[] parcare;
		}
	};
}