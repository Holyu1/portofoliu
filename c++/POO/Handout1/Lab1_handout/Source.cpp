#ifndef NULL
#define NULL 0
#endif
static float dobanda_anuala = 3.75f;
static double comision_retragere = 2.5;
//ATENTIE!!!
//Sunt punctate doar solutiile originale si individuale
//Orice incercare de frauda va duce la pierderea intregului punctaj de la seminar
//Signatura functiilor nu se poate modifica, doar continutul lor

																												//Conventie laborator: variabilele locale de tip pointer se denumesc cu prefixul ptr_
//1. Pentru a testa proiectul de teste unitare, scrieti corpul functiei de mai jos
//astfel incat sa returneze soldul final al unui cont: pornind de la soldul initial,
//se adauga depunerea si se scade retragerea
//(soldul final poate fi si negativ - descoperire de cont)
long calculeaza_sold_final(int sold_initial, int depunere, int retragere)
{
	return sold_initial + depunere - retragere;
}
//2. Un client cauta un cont care nu exista in baza de date a bancii.
//Definiti in functia urmatoare un pointer la double, initializati-l cu NULL
//si returnati acest pointer
double* cauta_cont_inexistent()
{
	double* ptr_p = NULL;
	return ptr_p;
}

//3. Definiti un pointer la float si initializati-l cu adresa
//variabilei globale dobanda_anuala, apoi returnati acest pointer
float* adresa_dobanda_anuala()
{
	float* p = &dobanda_anuala;
	return p;
}

//4. Functia de mai jos primeste ca parametru un pointer la double
//care indica soldul unui cont.
//Retrageti din sold comisionul de retragere (variabila globala comision_retragere),
//modificand DIRECT valoarea aflata la adresa primita, apoi returnati noul sold
double aplica_comision(double* sold)
{
	*sold = *sold - comision_retragere;
	return *sold;
}

//5. Functia de mai jos primeste ca parametru un pointer la int
//care indica ID-ul unui cont dintr-un vector de ID-uri.
//Returnati adresa ID-ului aflat cu 3 pozitii mai departe in vector
//utilizand operatori specifici pointerilor (fara operatorul [])
int* adresa_cont_peste_trei(int* id_cont)
{
	return id_cont + 3;
}

//6. Functia de mai jos primeste ca parametru un pointer la long
//care indica o tranzactie dintr-un istoric de tranzactii (vector de long).
//Returnati VALOAREA tranzactiei aflate la adresa mai mica cu 3 * sizeof(long)
//fata de adresa primita, utilizand operatori specifici pointerilor (fara operatorul [])
long valoare_tranzactie_anterioara(long* tranzactie)
{
	return *(tranzactie - 3);
}

//7. Functia de mai jos primeste ca parametri 2 pointeri la double
//care indica doua solduri din acelasi vector de solduri.
//Returnati distanta dintre ele, exprimata in numar de elemente de tip double
//(diferenta dintre cei doi pointeri)
//8. Asigurati-va ca rezultatul este tot timpul pozitiv sau zero
//(indiferent de ordinea din memorie a pointerilor), fara a folosi functii de biblioteca (ex. abs)
int distanta_intre_solduri(double* sold1, double* sold2)
{
	int val = 0;
	if (sold2 - sold1 > 0)
		val = sold2 - sold1;
	else
		val = sold1 - sold2;
	return val;
}

//9. Functia de mai jos primeste ca parametru un pointer la pointer la int.
//Il putem privi ca pe un card: cardul retine adresa contului, iar la adresa contului se afla soldul.
//Inchideti contul: returnati soldul existent si apoi setati soldul la 0,
//accesand valoarea prin dubla dereferentiere
int inchide_cont(int** card)
{
	int sold = **card;
	**card = 0;
	return sold; 
}
//10. Functia de mai jos este similara cu cea de mai sus, insa pointerul primit este de tip void**
//Al doilea parametru indica tipul soldului:
//   'I' -> soldul este un int (suma intreaga in lei)
//   'D' -> soldul este un double (suma cu zecimale)
//Transformati pointerul primit in tipul corespunzator si returnati valoarea soldului
//(de data aceasta FARA a modifica soldul).
//Pentru orice alt caracter primit ca tip, returnati -1
double citeste_sold_generic(void** pointer, char tip_sold)
{
	if (tip_sold == 'I')
	{
		int i = **((int**)pointer);
		return i;
	}
	else if (tip_sold == 'D')
	{
		double** i = (double**)pointer;
		return **i;
	}
	else
		return -1;
}
int main()
{
	
}