#include "CppUnitTest.h"
#include <cmath>
#include <cstring>
#include "../Handout2/Source.cpp"

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

namespace UnitTests
{
	namespace Utilitare
	{
		int** creare_matrice(int linii, int coloane, const int* valori)
		{
			int** m = new int* [linii];
			for (int i = 0; i < linii; i++)
			{
				m[i] = new int[coloane];
				for (int j = 0; j < coloane; j++)
				{
					m[i][j] = valori[i * coloane + j];
				}
			}
			return m;
		}

		void stergere_matrice(int** m, int linii)
		{
			for (int i = 0; i < linii; i++)
			{
				delete[] m[i];
			}
			delete[] m;
		}

		bool aproape_egal(float a, float b)
		{
			return fabs(a - b) < 0.001;
		}
	}

	TEST_CLASS(TesteUnitare)
	{
	public:

		TEST_METHOD(_01TestareNumarShorts)
		{
			int rezultat = numar_videouri_shorts();
			Assert::IsTrue(5 == rezultat, L"Functia nu returneaza numarul corect de videouri Shorts");
		}

		TEST_METHOD(_02TestareRatingMinim)
		{
			float* v = new float[5];
			v[0] = 4.5f; v[1] = 3.2f; v[2] = 5.0f; v[3] = 1.7f; v[4] = 4.9f;

			Assert::IsTrue(Utilitare::aproape_egal(-1, rating_minim(nullptr, 3)), L"Functia nu returneaza -1 pentru un vector nullptr");
			Assert::IsTrue(Utilitare::aproape_egal(-1, rating_minim(v, 0)), L"Functia nu returneaza -1 pentru dimensiunea 0");
			Assert::IsTrue(Utilitare::aproape_egal(-1, rating_minim(v, -2)), L"Functia nu returneaza -1 pentru o dimensiune negativa");

			float rezultat = rating_minim(v, 5);
			Assert::IsTrue(Utilitare::aproape_egal(1.7f, rezultat), L"Functia nu returneaza ratingul minim corect");

			v[0] = 1.1f;
			rezultat = rating_minim(v, 5);
			Assert::IsTrue(Utilitare::aproape_egal(1.1f, rezultat), L"Functia nu returneaza ratingul minim cand acesta este primul element");

			v[0] = 4.5f;
			v[4] = 1.2f;
			rezultat = rating_minim(v, 5);
			Assert::IsTrue(Utilitare::aproape_egal(1.2f, rezultat), L"Functia nu returneaza ratingul minim cand acesta este ultimul element");

			delete[] v;
		}

		TEST_METHOD(_03TestareSlug)
		{
			char titlu[] = "Tutorial C++ pointeri";
			char* slug = creare_slug(titlu);
			Assert::IsTrue(slug != nullptr, L"Functia returneaza nullptr pentru un titlu valid");
			Assert::IsTrue(slug != titlu, L"Functia nu returneaza o copie noua (copia este superficiala)");
			Assert::IsTrue(strcmp(slug, "Tutorial-C++-pointeri") == 0, L"Slug-ul returnat nu este corect");
			Assert::IsTrue(strcmp(titlu, "Tutorial C++ pointeri") == 0, L"Functia a modificat titlul original");
			delete[] slug;

			slug = creare_slug("Shorts");
			Assert::IsTrue(slug != nullptr && strcmp(slug, "Shorts") == 0, L"Functia nu functioneaza pentru un titlu fara spatii");
			delete[] slug;

			Assert::IsTrue(creare_slug(nullptr) == nullptr, L"Functia nu returneaza nullptr pentru un titlu nullptr");
		}

		TEST_METHOD(_04TestareLungimeFaraSpatii)
		{
			int rezultat = lungime_fara_spatii("Review laptop 2026", "Cel mai bun");
			Assert::IsTrue(25 == rezultat, L"Functia nu returneaza lungimea corecta");

			rezultat = lungime_fara_spatii("Shorts", "");
			Assert::IsTrue(6 == rezultat, L"Functia nu functioneaza pentru o descriere goala");

			rezultat = lungime_fara_spatii("", "   ");
			Assert::IsTrue(0 == rezultat, L"Functia nu trebuie sa numere spatiile");
		}

		TEST_METHOD(_05TestareAcelasiCanal)
		{
			string canal = "TechRomania";
			char varianta[] = "techROMANIA";

			Assert::IsTrue(acelasi_canal(canal, "TechRomania"), L"Functia nu recunoaste doua nume identice");
			Assert::IsTrue(acelasi_canal(canal, varianta), L"Functia nu ignora diferenta dintre litere mari si litere mici");
			Assert::IsFalse(acelasi_canal(canal, "TechRomani"), L"Functia considera egale doua nume de lungimi diferite");
			Assert::IsFalse(acelasi_canal(canal, "TechRomaniaa"), L"Functia considera egale doua nume de lungimi diferite");
			Assert::IsFalse(acelasi_canal("Gaming", "Gamink"), L"Functia considera egale doua nume diferite");
			Assert::IsFalse(acelasi_canal(canal, nullptr), L"Functia nu returneaza false pentru un nume nullptr");
		}

		TEST_METHOD(_06TestareMatriceDiagonalaPozitiva)
		{
			int valori[] = { 5, 0, 0,
							 0, 2, 0,
							 0, 0, 9 };
			int** z = Utilitare::creare_matrice(3, 3, valori);

			Assert::IsTrue(matrice_diagonala_pozitiva(z, 3, 3), L"Functia nu recunoaste o matrice diagonala pozitiva");
			Assert::IsFalse(matrice_diagonala_pozitiva(z, 2, 3), L"Matricea trebuie sa fie patratica");

			z[0][2] = 4;
			Assert::IsFalse(matrice_diagonala_pozitiva(z, 3, 3), L"Functia nu verifica elementele din afara diagonalei");
			z[0][2] = 0;

			z[1][1] = 0;
			Assert::IsFalse(matrice_diagonala_pozitiva(z, 3, 3), L"Elementele de pe diagonala trebuie sa fie strict pozitive");
			z[1][1] = -3;
			Assert::IsFalse(matrice_diagonala_pozitiva(z, 3, 3), L"Elementele de pe diagonala trebuie sa fie strict pozitive");

			Assert::IsFalse(matrice_diagonala_pozitiva(nullptr, 3, 3), L"Functia nu returneaza false pentru o matrice nullptr");

			Utilitare::stergere_matrice(z, 3);
		}

		TEST_METHOD(_07TestareMaximPeColoane)
		{
			int valori[] = { 15, -2, 40, -7,
							 -5, -8, 12, -1,
							 33, -4,  7, -9 };
			int** z = Utilitare::creare_matrice(3, 4, valori);

			int* rezultat = maxim_pe_coloane(z, 3, 4);
			Assert::IsTrue(rezultat != nullptr, L"Functia returneaza nullptr pentru o matrice valida");
			Assert::IsTrue(rezultat[0] == 33, L"Functia nu returneaza vectorul de valori maxime corect");
			Assert::IsTrue(rezultat[1] == -2, L"Functia nu returneaza corect maximul unei coloane cu valori negative");
			Assert::IsTrue(rezultat[2] == 40, L"Functia nu returneaza vectorul de valori maxime corect");
			Assert::IsTrue(rezultat[3] == -1, L"Functia nu returneaza corect maximul unei coloane cu valori negative");
			delete[] rezultat;

			Assert::IsTrue(maxim_pe_coloane(nullptr, 3, 4) == nullptr, L"Functia nu returneaza nullptr pentru o matrice nullptr");
			Assert::IsTrue(maxim_pe_coloane(z, 0, 4) == nullptr, L"Functia nu returneaza nullptr pentru dimensiuni invalide");

			Utilitare::stergere_matrice(z, 3);
		}

		TEST_METHOD(_08TestareMaximPeColoaneCaSir)
		{
			int valori[] = { 15, -2, 40, -7,
							 -5, -8, 12, -1,
							 33, -4,  7, -9 };
			int** z = Utilitare::creare_matrice(3, 4, valori);

			char* rezultat = maxim_pe_coloane_ca_sir(z, 3, 4);
			Assert::IsTrue(rezultat != nullptr, L"Functia returneaza nullptr pentru o matrice valida");
			Assert::IsTrue(strcmp(rezultat, "33;-2;40;-1") == 0, L"Functia nu returneaza sirul de caractere corect");
			delete[] rezultat;

			rezultat = maxim_pe_coloane_ca_sir(z, 3, 1);
			Assert::IsTrue(rezultat != nullptr && strcmp(rezultat, "33") == 0, L"Functia nu functioneaza pentru o singura coloana (fara separator)");
			delete[] rezultat;

			Assert::IsTrue(maxim_pe_coloane_ca_sir(nullptr, 3, 4) == nullptr, L"Functia nu returneaza nullptr pentru o matrice nullptr");

			Utilitare::stergere_matrice(z, 3);
		}

		TEST_METHOD(_09TestareEliminaDinPlaylist)
		{
			int* v = new int[5];
			v[0] = 101; v[1] = 205; v[2] = 333; v[3] = 478; v[4] = 512;

			int* rezultat = elimina_din_playlist(v, 5, 2);
			Assert::IsTrue(rezultat != nullptr, L"Functia returneaza nullptr pentru o pozitie valida");
			Assert::IsTrue(rezultat != v, L"Functia trebuie sa returneze un vector nou");
			Assert::IsTrue(rezultat[0] == 101 && rezultat[1] == 205 && rezultat[2] == 478 && rezultat[3] == 512,
				L"Functia nu elimina corect un element din mijloc");
			delete[] rezultat;

			rezultat = elimina_din_playlist(v, 5, 0);
			Assert::IsTrue(rezultat != nullptr, L"Functia returneaza nullptr pentru o pozitie valida");
			Assert::IsTrue(rezultat[0] == 205 && rezultat[1] == 333 && rezultat[2] == 478 && rezultat[3] == 512,
				L"Functia nu elimina corect primul element");
			delete[] rezultat;

			rezultat = elimina_din_playlist(v, 5, 4);
			Assert::IsTrue(rezultat != nullptr, L"Functia returneaza nullptr pentru o pozitie valida");
			Assert::IsTrue(rezultat[0] == 101 && rezultat[1] == 205 && rezultat[2] == 333 && rezultat[3] == 478,
				L"Functia nu elimina corect ultimul element");
			delete[] rezultat;

			Assert::IsTrue(v[0] == 101 && v[1] == 205 && v[2] == 333 && v[3] == 478 && v[4] == 512,
				L"Functia a modificat vectorul original");

			Assert::IsTrue(elimina_din_playlist(v, 5, 5) == nullptr, L"Functia nu returneaza nullptr pentru o pozitie prea mare");
			Assert::IsTrue(elimina_din_playlist(v, 5, -1) == nullptr, L"Functia nu returneaza nullptr pentru o pozitie negativa");
			Assert::IsTrue(elimina_din_playlist(nullptr, 5, 1) == nullptr, L"Functia nu returneaza nullptr pentru un vector nullptr");

			delete[] v;
		}

		TEST_METHOD(_10TestareDezarhivareJurnal)
		{
			char* rezultat = dezarhivare_jurnal("3F2HK");
			Assert::IsTrue(rezultat != nullptr && strcmp(rezultat, "FFFHHK") == 0, L"Sirul returnat nu este corect");
			delete[] rezultat;

			rezultat = dezarhivare_jurnal("S7HF3K");
			Assert::IsTrue(rezultat != nullptr && strcmp(rezultat, "SHHHHHHHFKKK") == 0, L"Sirul returnat nu este corect");
			delete[] rezultat;

			rezultat = dezarhivare_jurnal("12K");
			Assert::IsTrue(rezultat != nullptr && strcmp(rezultat, "KKKKKKKKKKKK") == 0, L"Functia nu functioneaza pentru un numar de repetari cu mai multe cifre");
			delete[] rezultat;

			rezultat = dezarhivare_jurnal("SHFK");
			Assert::IsTrue(rezultat != nullptr && strcmp(rezultat, "SHFK") == 0, L"Functia nu functioneaza pentru un jurnal fara repetari");
			delete[] rezultat;

			rezultat = dezarhivare_jurnal("");
			Assert::IsTrue(rezultat != nullptr && strcmp(rezultat, "") == 0, L"Functia nu functioneaza pentru un jurnal gol");
			delete[] rezultat;

			Assert::IsTrue(dezarhivare_jurnal(nullptr) == nullptr, L"Functia nu returneaza nullptr pentru un sir nullptr");
		}
	};
}