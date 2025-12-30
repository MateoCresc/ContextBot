# SoDAlert

## Description
A tool that helps us follow the SOD and EOD posting good practices.

## Technologies
  - .Net 6.0
  - Azure Functions
  - SQL Server
  - Entity Framework Core & Entity Framework Tools (for migrations)

## Requirements
The running version of this project is located in the develop branch.
The main branch may not be up to date.
To run this project locally, you’ll need access to a local SQL Server database.
This can be set up using Entity Framework migrations.
Several sensitive configuration values must be added to your user secrets before testing:

  - RefreshToken
      - To obtain your own RefreshToken, you must request it from the Microsoft Identity endpoint using a tool like Postman.
      Use the OAuth 2.0 Authorization tab and complete the following fields:


      ### Copy this example for common fields:
      <pre>
    - Callback URL -> http://localhost:3000/callback
    - Auth URL -> https://login.microsoftonline.com/a1dd2fc9-baa2-4940-913a-554b9aff40ef/oauth2/v2.0/authorize
    - Access Token URL -> https://login.microsoftonline.com/a1dd2fc9-baa2-4940-913a-554b9aff40ef/oauth2/v2.0/token
    - Client ID -> ca8ddfca-778c-4849-bb45-46db4fb576c0
    - Client Secret -> must be granted by your team
    - Scope -> https://graph.microsoft.com/.default offline_access
      </pre>
      Then proceed to click "Get New Access Token" and copy your new Refresh_Token.


<img width="994" height="731" alt="image" src="https://github.com/user-attachments/assets/9412c0a7-a988-40cb-b3ee-8ec3fd508fff" />
      

  - ClientSecret this value must be provided by the dev team
  - ConnectionString to your local DB
     - For migrations you need to set your ConnectionStrings as in the image example below
     - Reference: Source=HereGoes_YourServer    Initial Catalog=your_local_db_name
     - after setting Connection String, go to the Package Administrator Console and execute the following command:
   <pre>Update-Database</pre>
   This will apply the latest migrations to your local database
   
  - NICE TO KNOW: Adjust Cron interval expressions as needed for testing "SodCheckCron", "TeamsSyncCron", "FirstEodCheckCron", "SecondEodCheckCron", "SecondSodCheckCron" and "RefreshTokenCron"

  ### This is an example for the structure:

  <pre>{
  "AzureADCredentials:RefreshToken": "Paste your generated Refresh Token",
  "AzureADCredentials:ClientSecret": "ExAmPlEcOdE",
  "ConnectionStrings": {
    "AzureSQLDatabase": "Data Source=DESKTOP-K7UJ9OI\\SQLEXPRESS;Initial Catalog=db_internal_app;Integrated Security=True;Connect Timeout=30;Encrypt=True;Trust Server Certificate=True;"
  },
  //"SodCheckCron": "0 0 15 31 12 Mon-Fri", // Beware! Scheduled time is in UTC+0
  "SodCheckCron": "0 26 21 * * Sat-Sun",
  /////////////////////////
  "TeamsSyncCron": "20 44 13 * * *", // Beware! Scheduled time is in UTC+0
  ////////////////////////
  "FirstEodCheckCron": "0 42 13 * * *", // Beware! Scheduled time is in UTC+0
  "SecondEodCheckCron": "0 08 18 * * Sat-Sun", // Beware! Scheduled time is in UTC+0
  "SecondSodCheckCron": "0 0 23 * * Sat-Sun", // Beware! Scheduled time is in UTC+0
  "RefreshTokenCron": "0 0 23 * *" // Beware! Scheduled time is in UTC+0

}
  </pre>

## Aditional settings for local enviroment
Inside the "appsettings.json" deployable list you can find "appsettings.Development.json" that contains many useful settings for your local enviroment