<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/logo-dark.svg">
  <img src="docs/img/logo-light.svg" alt="MemoryCard" width="380">
</picture>

<h3>Todos los juegos sueltos, en un solo estante.</h3>

Un lanzador liviano para los juegos de PC que no están en ninguna tienda.<br>Los encuentra en su carpeta, les pone portada, cuenta las horas y guarda una copia de las partidas.

<a href="https://github.com/gustavoffc/memorycard/releases/latest/download/MemoryCard.zip">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/download-es-dark.svg">
    <img src="docs/img/download-es-light.svg" alt="Descargar para Windows" height="56">
  </picture>
</a>
<br><br>

[![Última versión](https://img.shields.io/github/v/release/gustavoffc/memorycard?label=versi%C3%B3n&color=4b4392)](https://github.com/gustavoffc/memorycard/releases/latest) ![Windows 11](https://img.shields.io/badge/Windows-11-4b4392) ![Python 3.12 o posterior](https://img.shields.io/badge/Python-3.12%2B-4b4392) [![Licencia MIT](https://img.shields.io/badge/licencia-MIT-4b4392)](LICENSE)

Gratis y de código abierto. El programa entero pesa unos 140 KB.

[English](README.md) | Español

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/portada-es-dark.webp">
  <img src="docs/img/portada-es-light.webp" alt="Vista de vitrina: el arte de Battle for Wesnoth ocupa la ventana, con el botón Jugar y las demás portadas en una fila" width="860">
</picture>

</div>

## Qué hace

| MemoryCard... | |
| --- | --- |
| **Encuentra los juegos** | Se elige la carpeta donde están. MemoryCard averigua qué programa inicia cada uno. |
| **Los viste** | Portada, fondo, logo, descripción y géneros salen de las páginas públicas de Steam, aunque el juego no venga de ahí. |
| **Cuenta las horas** | Por día, mes y año, con resumen semanal, mensual y anual. También de los juegos que se abren sin él. |
| **Cuida las partidas** | Las copia cada vez que se cierra un juego, y puede devolver una si se vuelve a instalar. |
| **Se ordena solo** | JRPG, terror, fantasía, roguelike... Los géneros se completan solos. Se pueden cambiar o inventar otros, y filtrar por ellos. |
| **No molesta** | La ventana se cierra durante el juego y vuelve al terminar. |

También lee discos de GameCube y Wii si [Dolphin](https://dolphin-emu.org) está en la misma carpeta que ellos.

## Temas animados

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/temas-dark.webp">
  <img src="docs/img/temas-light.webp" alt="Los cuatro temas animados: un torii en el mar al atardecer, una luna con un moño rosa, una ciudad de neón con una ballena de luz y un castillo con un dragón" width="860">
</picture>

**Torii**, **Luna mágica**, **Ciudad neón** y **Reino del dragón**. Cada uno tiene versión de noche y de día, y solo se mueven mientras se mira la ventana.

<table>
  <tr>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/img/tema-torii-es-dark.webp">
        <img src="docs/img/tema-torii-es-light.webp" alt="Biblioteca con el tema Torii, filtrada por fantasía">
      </picture>
      <br><b>Torii</b><br>Faroles, pétalos de cerezo y olas como las de los grabados antiguos.
    </td>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/img/tema-luna-es-dark.webp">
        <img src="docs/img/tema-luna-es-light.webp" alt="Biblioteca con el tema Luna mágica, filtrada por plataformas">
      </picture>
      <br><b>Luna mágica</b><br>Cintas, corazones y nubes rosas.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/img/tema-ciudad-es-dark.webp">
        <img src="docs/img/tema-ciudad-es-light.webp" alt="Biblioteca con el tema Ciudad neón, filtrada por disparos">
      </picture>
      <br><b>Ciudad neón</b><br>Lluvia, carteles de neón, un tren y una ballena de luz.
    </td>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/img/tema-reino-es-dark.webp">
        <img src="docs/img/tema-reino-es-light.webp" alt="Biblioteca con el tema Reino del dragón, filtrada por fantasía">
      </picture>
      <br><b>Reino del dragón</b><br>Una fogata, un castillo y algo que vuela por encima.
    </td>
  </tr>
</table>

También hay doce temas de color, cualquier color a elección, una imagen o un GIF propio, o el modo inicial: la ventana toma los colores del juego seleccionado.

## Un recorrido

<table>
  <tr>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/img/juego-es-dark.webp">
        <img src="docs/img/juego-es-light.webp" alt="Página de OpenTTD con sus horas, descripción, géneros y partidas">
      </picture>
      <br><b>Cada juego tiene su página</b><br>Jugar, horas, géneros, partidas y actividad.
    </td>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/img/mural-es-dark.webp">
        <img src="docs/img/mural-es-light.webp" alt="Vista de mural con 21 portadas">
      </picture>
      <br><b>Tres formas de ver la biblioteca</b><br>Lista, mural y vitrina.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/img/estadisticas-es-dark.webp">
        <img src="docs/img/estadisticas-es-light.webp" alt="Estadísticas de un mes, con las horas por día y los juegos más jugados">
      </picture>
      <br><b>El mes en números</b><br>Qué se jugó, cuándo y qué quedó olvidado.
    </td>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/img/resumen-es-dark.webp">
        <img src="docs/img/resumen-es-light.webp" alt="Resumen del año con un calendario de los días jugados">
      </picture>
      <br><b>El resumen del año</b><br>También por semana y por mes.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/img/partidas-es-dark.webp">
        <img src="docs/img/partidas-es-light.webp" alt="Lista de partidas con la cantidad de copias de cada juego">
      </picture>
      <br><b>Partidas con historia</b><br>Una copia nueva solo cuando algo cambió.
    </td>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/img/generos-es-dark.webp">
        <img src="docs/img/generos-es-light.webp" alt="Ventana de edición con los géneros de un juego, algunos elegidos">
      </picture>
      <br><b>Géneros a gusto</b><br>Los de Steam, otros o propios.
    </td>
  </tr>
</table>

<sub>Las capturas usan juegos de código abierto y horas inventadas.</sub>

## Cómo empezar

1. **Instale [Python](https://www.python.org/downloads/windows/)** 3.12 o posterior, si no lo tiene. Las opciones que vienen marcadas alcanzan.
2. **[Descargue MemoryCard](https://github.com/gustavoffc/memorycard/releases/latest/download/MemoryCard.zip)** y extráigalo donde prefiera.
3. **Abra `MemoryCard.pyw`** y elija la carpeta de juegos. Alcanza con una subcarpeta por juego:

```text
Juegos
├── Battle for Wesnoth
├── Mindustry
└── SuperTux
```

Comienza en inglés. El español se elige en la bienvenida o en Ajustes.

**Crear acceso directo**, en esos mismos dos lugares, pone MemoryCard en el escritorio y en el menú Inicio con su propio ícono. Es la forma recomendada de abrirlo.

La bienvenida también muestra dos opciones que vienen activadas: abrir MemoryCard al encender la computadora y contar los juegos que se abren sin él. Se pueden desmarcar ahí mismo o cambiar después en Ajustes, en **Inicio y segundo plano**. Nada se configura hasta presionar **Comenzar**.

## Privacidad

**La biblioteca queda en la computadora.** No hay cuenta, publicidad ni seguimiento.

Solo se conecta a internet para esto:

| Dónde | Para qué | Qué envía |
| --- | --- | --- |
| Steam | Portada, descripción y géneros | El nombre o el número del juego |
| [GameTDB](https://www.gametdb.com) | Portadas de GameCube y Wii | El código del disco |
| GitHub | La lista de [Ludusavi](https://github.com/mtkennerly/ludusavi-manifest) con el lugar donde cada juego guarda, y las versiones nuevas de MemoryCard | Nada |

Todo lo que recuerda está en la carpeta `datos`, junto al programa. Para contar las horas mira qué programas están abiertos, y eso nunca sale de la computadora.

## Preguntas

<details>
<summary><b>¿Mueve o modifica los juegos?</b></summary>
<br>

No. Solo lee la carpeta. Lo único que toca un juego es **Eliminar del disco**, que primero pregunta, copia la partida y usa la Papelera de reciclaje.

</details>

<details>
<summary><b>¿Dónde quedan las copias de las partidas?</b></summary>
<br>

Dentro de la carpeta de juegos, en **Partidas guardadas** (o **Saved games**, si la primera copia se hizo con el programa en inglés). Se puede agregar un segundo lugar, como un pendrive o una carpeta sincronizada, que guarda solo la última copia de cada juego. Nada se elimina automáticamente.

</details>

<details>
<summary><b>¿Y si no encuentra la partida de un juego?</b></summary>
<br>

En la página del juego se puede elegir la carpeta a mano. Solo hace falta una vez.

</details>

<details>
<summary><b>Eligió otro juego u otra portada. ¿Se puede corregir?</b></summary>
<br>

Sí, con **Editar**. Se puede buscar otra ficha de Steam, usar imágenes propias, cambiar los géneros o elegir qué programa inicia el juego.

</details>

<details>
<summary><b>¿Funciona con juegos de Steam o de otras tiendas?</b></summary>
<br>

Se puede agregar cualquier programa con **Agregar un juego**. Las tiendas que ya sincronizan las partidas no necesitan las copias.

</details>

<details>
<summary><b>¿Cuenta los juegos que se abren sin MemoryCard?</b></summary>
<br>

Sí. Para eso se inicia con Windows y permanece en segundo plano, con unos 45 MB de memoria. Se puede desactivar en la bienvenida o en Ajustes, en **Inicio y segundo plano**. Si ya usaba MemoryCard antes de la versión 1.5, queda como lo tenía. También copia la partida al cerrar el juego. Los juegos de Dolphin solo cuentan si se abren desde MemoryCard.

</details>

<details>
<summary><b>¿Se puede hacer un tema animado propio?</b></summary>
<br>

Sí. Lo más fácil es un GIF o un WebP animado, desde Ajustes. Quien sepa dibujar con código puede poner un archivo `.js` en `datos/temas`. El formato está explicado en [`web/color.js`](web/color.js), y los cuatro temas de [`web/temas`](web/temas) sirven de ejemplo. Si un tema no carga, Ajustes indica qué archivo es.

</details>

<details>
<summary><b>¿Cómo se actualiza o se quita?</b></summary>
<br>

Se actualiza solo. Cuando hay una versión nueva aquí, la descarga, la revisa y la instala la próxima vez que se abre MemoryCard. La biblioteca se conserva. Se puede desactivar, o instalar una versión en el momento, en Ajustes, en **Actualizaciones y contacto**. Las versiones anteriores a la 1.4 todavía no lo hacen: extraiga la nueva encima, solo por esta vez.

Para quitarlo, desactive **Abrir con Windows** y **Juegos abiertos por fuera** en Ajustes, en **Inicio y segundo plano**, ciérrelo y elimine la carpeta y los accesos directos. Las copias de las partidas quedan en la carpeta de juegos.

</details>

¿Algo falló? [Informe el error](https://github.com/gustavoffc/memorycard/issues).

## Para quienes programan

Usa solo lo que trae Python, y Microsoft Edge para mostrar la ventana. No hay nada que compilar ni instalar.

```powershell
git clone https://github.com/gustavoffc/memorycard.git
cd memorycard
python pruebas.py
```

Una carpeta creada con `git clone` no se actualiza sola, para no reemplazar cambios propios. Se usa `git pull`.

| Carpeta | Qué contiene |
| --- | --- |
| [`memcard`](memcard) | Buscar juegos, contar el tiempo, copiar y devolver partidas, y el servidor local |
| [`web`](web) | La ventana, en HTML, CSS y JavaScript sin agregados |
| [`web/temas`](web/temas) | Los temas animados, dibujados con código |
| [`pruebas.py`](pruebas.py) | Las pruebas |

## Gracias

A [Ludusavi](https://github.com/mtkennerly/ludusavi) por su lista de partidas, a [GameTDB](https://www.gametdb.com) por las portadas de consola, y a quienes hacen los juegos de código abierto de las capturas.

MemoryCard no tiene relación con Valve, Steam ni Nintendo. Las portadas y los nombres pertenecen a sus dueños.

## Licencia

[MIT](LICENSE) para el código. Saku y Mochi, los personajes de [`web/saku-mochi.png`](web/saku-mochi.png), quedan fuera de esa licencia: © 2026 Gustavo Fernández Calvi, todos los derechos reservados.
