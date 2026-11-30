#include <stdint.h>

static int32_t cuadrado(int32_t valor) {
    return valor * valor;
}

int main(void) {
    int32_t suma = 0;
    for (int32_t i = 1; i <= 5; i++) {
        suma += cuadrado(i);
    }
    return suma;
}
