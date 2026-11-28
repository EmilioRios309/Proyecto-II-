#include <stdio.h>

/* Programa de prueba valido: promedio y conteo */
int main() {
    int n, i;
    float suma = 0.0, promedio;
    char opcion = 'a';
    bool par;

    printf("Cuantos numeros? ");
    scanf("%d", &n);

    for (i = 0; i < n; i++) {
        float x;
        printf("Numero %d: ", i + 1);
        scanf("%f", &x);
        suma += x;
    }

    if (n > 0 && suma >= 0.0) {
        promedio = suma / n;
        printf("Promedio = %f\n", promedio);
    } else {
        printf("Sin datos\n");
    }

    par = (n % 2) == 0;
    while (n > 0 && !par) {
        n -= 1;
        par = !par;
    }
    printf("n = %d, opcion = %c\n", n, opcion);
    return 0;
}
