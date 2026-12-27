#include <iostream>
#include <string>
#include <cstring>
using namespace std;
static int durate_playlist[]{ 245, 58, 1200, 60, 15, 734, 47, 3600, 59 };

//ATENTIE!!!
//Sunt punctate doar solutiile originale si individuale
//Orice incercare de frauda va duce la pierderea intregului punctaj de la seminar
//Signatura functiilor nu se poate modifica, doar continutul lor

//PRECIZARI GENERALE
// - memoria returnata de functii se aloca OBLIGATORIU cu new[] (testele o elibereaza cu delete[])
// - in Visual Studio, functiile strcpy, strcat, sprintf genereaza eroare (functii nesigure)
//   folositi variantele sigure: strcpy_s, strcat_s, sprintf_s


//1. durate_playlist este un vector global alocat static ce contine durata (in secunde)
//a fiecarui video dintr-un playlist
//Determinati numarul de elemente al vectorului folosind operatorul sizeof
//(fara a scrie explicit dimensiunea vectorului) si returnati numarul de videouri de tip Shorts
//Un video este de tip Shorts daca durata sa este de cel mult 60 de secunde
int numar_videouri_shorts()
{
	int n = sizeof(durate_playlist) / sizeof(*durate_playlist);
	int nr = 0;
	for (int i = 0; i < n; i++)
		if (durate_playlist[i] <= 60)
			nr++;

	return nr;
}

//2. Functia de mai jos primeste un vector alocat dinamic ce contine ratingurile
//(note intre 1 si 5) primite de un video, alaturi de dimensiunea vectorului
//Returnati ratingul MINIM din vector
//Daca vectorul este nullptr sau dimensiunea este <= 0, functia returneaza -1
float rating_minim(float* ratinguri, int dimensiune)
{
	if (ratinguri == 0 || dimensiune <= 0)
		return -1;

	float MINIM = ratinguri[0];
	for (int i = 1; i < dimensiune; i++)
		if (ratinguri[i] < MINIM)
			MINIM = ratinguri[i];
	return MINIM;
}

//3. Functia de mai jos primeste titlul unui video si returneaza "slug"-ul acestuia
//(varianta titlului folosita in link-uri): o COPIE NOUA a titlului, alocata dinamic,
//in care fiecare spatiu este inlocuit cu caracterul '-'
//ex: "Tutorial C++ pointeri" => "Tutorial-C++-pointeri"
//Titlul original NU trebuie modificat
//Daca titlul primit este nullptr, functia returneaza nullptr
char* creare_slug(const char* titlu)
{
	if (titlu != nullptr)
	{
		int i;
		char* t = new char[strlen(titlu) + 1];
		strcpy_s(t, strlen(titlu) + 1, titlu);
		for (i = 0; i <= strlen(t) - 1; i++)
			if (*(t + i) == ' ')
				*(t + i) = '-';
		return t;
	}
	return nullptr;
}
//4. Functia de mai jos primeste titlul si descrierea unui video, ca stringuri
//Returnati numarul total de caractere din cele doua stringuri, FARA a numara spatiile
//ex: titlul "Review laptop" si descrierea "Cel mai bun" => 12 + 9 = 21
int lungime_fara_spatii(string titlu, string descriere)
{
	int i, k = 0;
	if (titlu.length() != 0)
	{
		for (i = 0; i <= titlu.length() - 1; i++)
			if (titlu[i] != ' ')
				k++;
	}
	if (descriere.length() != 0)
	{
		for (i = 0; i <= descriere.length() - 1; i++)
			if (descriere[i] != ' ')
				k++;
	}
	return k;
}
//5. Functia de mai jos primeste numele a doua canale (un string si un const char*)
//si returneaza true daca acestea reprezinta acelasi canal
//Numele canalelor NU tin cont de litere mari / litere mici
//ex: "TechRomania" si "techROMANIA" reprezinta acelasi canal
//Daca al doilea nume este nullptr, functia returneaza false
bool acelasi_canal(string canal1, const char* canal2)
{
	if (canal2 == nullptr)
		return false;
	if (canal1.length() != strlen(canal2))
		return false;
	int i;
	for (i = 0; i <= strlen(canal2) - 1; i++)
		if (canal1[i] != canal2[i])
		{
			if (canal1[i] >= 'A' && canal1[i] <= 'Z') {
				if (canal1[i] + 32 != canal2[i])
					return false;
			}
			else if (canal1[i] >= 'a' && canal1[i] <= 'z') {
				if (canal1[i] != canal2[i] + 32)
					return false;
			}else
				return false;
		}
	return true;
}

//6. Functia de mai jos primeste o matrice alocata dinamic (matricea de recomandari dintre videouri),
//precum si numarul de linii si de coloane
//Functia returneaza true daca matricea este "diagonala pozitiva", adica:
// - este patratica
// - toate elementele din afara diagonalei principale sunt 0
// - toate elementele de pe diagonala principala sunt strict pozitive (> 0)
//Pentru o matrice nullptr functia returneaza false
bool matrice_diagonala_pozitiva(int** matrice, int linii, int coloane)
{
	if (matrice == nullptr)
		return false;
	if (linii != coloane)
		return false;
	int i, j;
	for (i = 0; i <= linii - 1; i++)
		for (j = 0; j <= coloane - 1; j++)
			if (i != j && matrice[i][j] != 0)
				return false;
			else if (i == j && matrice[i][j] <= 0)
				return false;
	return true;
}

//7. Functia de mai jos primeste o matrice alocata dinamic ce contine variatia zilnica a numarului de abonati:
//fiecare linie reprezinta un canal, iar fiecare coloana reprezinta o zi
//(valorile pot fi negative daca un canal a pierdut abonati in acea zi)
//Returnati un vector alocat dinamic ce contine, pentru FIECARE ZI (coloana), maximul valorilor de pe linii
//Vectorul va contine atatea elemente cate coloane are matricea
//Daca matricea este nullptr sau dimensiunile sunt <= 0, returnati nullptr
int* maxim_pe_coloane(int** matrice, int linii, int coloane)
{
	if (matrice == nullptr || linii <= 0 || coloane <= 0)
		return nullptr;
	int i, j;
	int* v = new int[coloane];
	for (j = 0; j <= coloane - 1; j++) {
		int max = INT_MIN;
		for (i = 0; i <= linii - 1; i++)
			if (matrice[i][j] > max)
				max = matrice[i][j];
		v[j] = max;
	}
	return v;
}

//8. Functia de mai jos este asemanatoare celei de mai sus, doar ca transforma elementele
//vectorului obtinut intr-un sir de caractere de tip char*, separate prin caracterul ';'
//ex: daca vectorul obtinut mai sus este [33, -2, 40, -1] atunci rezultatul va fi "33;-2;40;-1"
//(fara separator la inceputul sau la finalul sirului)
//Daca matricea este nullptr sau dimensiunile sunt <= 0, returnati nullptr
//Este permis apelul functiei precedente pentru a nu duplica cod
char* maxim_pe_coloane_ca_sir(int** matrice, int linii, int coloane)
{
	int* u = maxim_pe_coloane(matrice, linii, coloane);
	if (u == nullptr)
		return nullptr;
	else
		{
			int i,j,k=0,max=INT_MIN;
			for (i = 0; i <= coloane - 1; i++)
			{
				int aux = u[i];
				while (aux != 0)
				{
					k++;
					aux = aux / 10;
				}
				if (u[i] < 0)
					k++;
				k++;
				if (k > max)
					max = k;
			}
			char* s = new char[k + 1];
			char* t = new char[max + 1];
			s[0] = '\0';
			t[0] = '\0';
			for (i = 0; i <= coloane - 1; i++)
			{
				sprintf_s(t, max + 1, "%d;", u[i]);
				strcat_s(s, k + 1, t);
			}
			s[k - 1] = '\0';
			delete[] t;
			t = nullptr;
			return s;
		}
}

//9. Functia de mai jos primeste un playlist (vector alocat dinamic ce contine ID-urile videourilor),
//dimensiunea sa si POZITIA (indexul) videoului ce se doreste a fi eliminat
//Returnati un vector NOU, alocat dinamic, cu (dimensiune - 1) elemente,
//ce contine videourile ramase, in aceeasi ordine
//Vectorul original NU se modifica si NU se dezaloca
//Daca vectorul este nullptr sau pozitia este invalida (< 0 sau >= dimensiune), returnati nullptr
int* elimina_din_playlist(int* playlist, int dimensiune, int pozitie)
{
	if (playlist == nullptr || pozitie < 0 || pozitie >= dimensiune)
		return nullptr;
	int i,*v=new int[dimensiune];
	for (i = 0; i <= dimensiune - 1; i++)
		v[i] = playlist[i];
	for (i = pozitie; i <= dimensiune - 2; i++)
		v[i] = v[i + 1];
	dimensiune--;
	return v;
}

//10. Jurnalul de redare al unui video retine calitatea folosita in fiecare secunda,
//codificata printr-o litera mare (ex: S = SD, H = HD, F = Full HD, K = 4K)
//Pentru a ocupa mai putin spatiu, jurnalul este salvat in forma ARHIVATA:
//atunci cand o litera apare de cel putin 2 ori consecutiv, ea este precedata de numarul de repetari
//ex: jurnalul "FFFHHK" este salvat ca "3F2HK"
//Functia de mai jos primeste un jurnal ARHIVAT si returneaza jurnalul DEZARHIVAT (alocat dinamic)
//ex1: "3F2HK" => "FFFHHK"
//ex2: "S7HF3K" => "SHHHHHHHFKKK"
//ex3: "12K" => "KKKKKKKKKKKK" (numarul de repetari poate avea mai multe cifre)
//precizare: sirul arhivat contine doar cifre si litere mari
//Daca sirul primit este nullptr, returnati nullptr
char* dezarhivare_jurnal(const char* arhiva)
{
	if (arhiva == nullptr)
		return nullptr;
	if (arhiva[0]=='\0') {
		char* copie = new char[1];
		copie[0] = '\0';
		return copie;
		delete[] copie;
		copie = nullptr;
	}
	int i = 0, nrlit, kt = 0,t=0;
	while (i <= strlen(arhiva) - 1 )
	{
		int k = 0;
		while (arhiva[i] >= '0' && arhiva[i] <= '9')
		{
			k = k * 10 + arhiva[i] - '0';
			i++;
		}
		if (k == 0)
			kt++;
		else
			kt = kt + k;
		i++;
	}
	i = 0;
	char* s = new char[kt + 1];
	while (i <= strlen(arhiva) - 1)
	{
		nrlit = 0;
		while (arhiva[i] >= '0' && arhiva[i] <= '9')
		{
			nrlit = nrlit * 10 + arhiva[i] - '0';
			i++;
		}
		if (nrlit == 0)
		{
				s[t] = arhiva[i];
				t++;
		}else
			for (int q = 0; q <= nrlit - 1; q++) // adaugi nrlit litere in t
			{
					s[t] = arhiva[i];
					t++;
			}
		i++;
	}
	s[t]='\0';
	return s;
}

int main()
{

}