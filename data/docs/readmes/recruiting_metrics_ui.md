## Build and configuration

Make sure [Node.js 20 LTS](https://nodejs.org/en/about/releases/) is installed.

To run the App in your local environment first make sure you run the `npm i` command to install the required npm packages. Following run `npx ng serve` to start the Angular dev server or `ng serve` if you installed Angular globally. You can also use the Visual Studio Code task <kbd>CTRL</kbd>+<kbd>SHIFT</kbd>+<kbd>P</kbd>, `Run task` and then `serve`.

Navigate to `http://localhost:4200/`. The app will automatically reload if you change any of the source files.

## Code scaffolding

Run `ng generate component component-name` to generate a new component. You can also use `ng generate directive|pipe|service|class|guard|interface|enum|module`.

## Build

Run `ng build --base-href /ui/ --configuration dynamic` to build the project. The build artifacts will be stored in the `dist/` directory.

Change the value of the custom header `Content-Security-Policy` inside of `dist/browser/web.config` to `default-src * 'unsafe-inline' 'unsafe-eval'; script-src * 'unsafe-inline' 'unsafe-eval'; connect-src * 'unsafe-inline'; img-src * data: blob: 'unsafe-inline'; frame-src *; style-src * 'unsafe-inline';`.

## Running unit tests

Run `ng test` to execute the unit tests via [Karma](https://karma-runner.github.io).

## Running end-to-end tests

Run `ng e2e` to execute the end-to-end tests via a platform of your choice. To use this command, you need to first add a package that implements end-to-end testing capabilities.

## Further help

To get more help on the Angular CLI use `ng help` or go check out the [Angular CLI Overview and Command Reference](https://angular.io/cli) page.