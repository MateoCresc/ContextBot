## Configuration
In your `secrets.json` file configure the connection string pointing to your local DB or set `UseMock` to use the data present in the `Craftlabs.API/Mocks` folder.

**DO NOT change this directly in the appsettings files as you'd be overriding settings for other developers. Always use secrets management with Visual Studio or Environment Variables.**
```
  "DB": {
    "Reporting": {
      "UseMock": false,
      "ConnectionString": "Data Source=localhost;Initial Catalog=craftlabs;Integrated Security=True;TrustServerCertificate=True"
    }
  }
```
## Run migrations for dev database
Run the following command from the `src/api` folder. Make sure your local database is configured when you are running migrations.
`dotnet ef database update --startup-project Craftlabs.API --project Craftlabs.Data`

## Running the API

Select the `http` or `Docker` launch configuration and run it.

**NOTE: Visual Studio 17.8 and .NET 8 SDK are required to launch the API.**

## Integration tests
These tests integrate automatically with a local running instance of the API by leveraging the Microsoft.AspNetCore.Mvc.Testing package.
Currently there are tests to make sure the correct roles and token signatures are sent to the reports endpoints.

# WIP -> ? 

1. View and DB models are subject to change.
2. Initial EF migration for a DB is present, but could change depending on the final model. This is present in the Data project.
3. Docker compose file is present which also runs an instance of MSSQL server, however, this needs to be configured and tested to connect the dockerized API with this DB.