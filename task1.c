#include <stdio.h>
#include <stdlib.h>
#include <time.h>

int main() {
    // Initialise le générateur de nombres aléatoires
    srand(time(NULL));

    // Utilisation de volatile pour éviter que le compilateur ne supprime le calcul
    volatile long long num1, num2, result;
    
    // Générer deux grands nombres aléatoires
    num1 = rand();
    num2 = rand();
    
    // Mesurer le temps d'exécution de 100 000 000 multiplications
    struct timespec start, end;
    clock_gettime(CLOCK_MONOTONIC, &start);
    
    for (long long i = 0; i < 100000000; i++) {
        result = num1 * num2;
    }
    
    clock_gettime(CLOCK_MONOTONIC, &end);
    
    // Calculer le temps écoulé en microsecondes
    double elapsed = (end.tv_sec - start.tv_sec) * 1000000.0;
    elapsed += (end.tv_nsec - start.tv_nsec) / 1000.0;
    
    // Afficher le temps pour UNE SEULE multiplication (en microsecondes)
    double time_per_mult = elapsed / 100000000.0;
    printf("%.10f\n", time_per_mult);
    
    return 0;
}
