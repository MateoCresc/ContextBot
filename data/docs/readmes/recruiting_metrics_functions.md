# Configuration

This project is using [Dynaconf](https://www.dynaconf.com/) to inject the settings and secret in the code. Settings are defined in the `settings.json` file and secrets in the `.secrets.json` files.

## Variables

`settings.json`:
- `sharepoint_lists`:
  - `<LIST_NAME>`:
    - `site_id`: the SharePoint site ID.
    - `list_id`: the SharePoint list ID.
    - `columns`: the colums we are retrieving from the Sharepont list items API.
    - `destination_container`: container name where the .csv file is going to be stored.

`.secrets.json`:
- `crafties_csv`: Contains Azure Storage Account settings for the crafties-csv container.
  - `connection_string`: the Azure storage account connection string.
  - `container`: the Azure storage container.
- `credentials`: Holds secrets for external services.

## Template

`.secrets.json`:
```
{
    "development": {
        "crafties_csv": {
            "storage_account": {
                "connection_string": "<YOUR_STORAGE_ACCOUNT_CONNECTION_STRING>",
                "container": "<YOUR_CONTAINER_NAME>"
            }
        },
        "credentials": {
            "CraftLabs": {
                "client_secret": "<YOUR_CRAFTLABS_CLIENT_SECRET>"
            }
        }
    }
}
```

# Run Azure function in local environment

To run the Azure function in your local environment, follow [Create a Python function in Azure from the command line](https://learn.microsoft.com/en-us/azure/azure-functions/create-first-function-cli-python) to set up your local environment and run the `func start` command in the project folder.

Additionally, you will need to create the `local.settings.json`:
- `ENV_FOR_DYNACONF`: The ENV_FOR_DYNACONF variable specifies the environment (e.g., development, production) in which the application will run.

```
{
  "IsEncrypted": false,
  "Values": {
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "AzureWebJobsFeatureFlags": "EnableWorkerIndexing",
    "AzureWebJobsStorage": "UseDevelopmentStorage=true",
    "ENV_FOR_DYNACONF": "development"
  }
  "Host": {
    "LocalHttpPort": 7073,
    "CORS": "*"
  }
}
```
# Set up Site permissions

To set up which app can read/write resources on which site, you can refer to the following guide:

1. Create an application registration in Azure portal and copy the App Id (Client Id) for later use (if you haven't one to use yet).
2. Assign the application permission **Sites.Selected** and **User.Read.All** to the app registration.
3. Get the target Site ID (you need **Sites.FullControl.All** permission or Global Admin in the Azure tenant) by sending a GET to https://graph.microsoft.com/v1.0/sites/craftlabs.sharepoint.com:/sites/Fercaveri2?$select=id. The returned response should have the "id" property, with something like: **craftlabs.sharepoint.com, 361cafff-021d-4889-81e1-302ab581cf53,3c2ab6a9-dd75-48b5-82bf-ed8bb59105ba** where the structure is: Hostname,Site ID,Web ID 
4. POST to https://graph.microsoft.com/v1.0/sites/(SITE ID FROM ABOVE)/permissions with the following body:

```
{
    "roles": [
        "read" //or "write"
    ],
    "grantedToIdentities": [
        {
            "application": {
                "id": "cfa6b32c-acaa-462b-b7b2-113c72c9faa7", // Client ID/App ID from your Azure app registration
                "displayName": "CraftLabs - Test"
            }
        }
    ]
}
```

Now your app should have access to the targeted site. For more information, refer to this [MS community guide](https://techcommunity.microsoft.com/t5/microsoft-sharepoint-blog/develop-applications-that-use-sites-selected-permissions-for-spo/ba-p/3790476).

# Get the user lists ID

To get the users list ID in sharepoint (to get the information that you will collect using the LookupId columns) open the following page: https://craftlabs.sharepoint.com/sites/(YOUR SITE)/_catalogs/users/detail.aspx and search in the HTMl for "listId" (without quotes). You will find a row with this: toolbarData['ListId']='THE USERS LIST ID';

# Database structure

To get the latest updates to the database, you need to run the migrations for the **Recruiting Metrics API**. This process will create or modify the tables and views of recruiting, as well as the tables in the `splinter` schema.

```
CREATE TABLE [dbo].[Users]
(
    [ObjectId] UNIQUEIDENTIFIER PRIMARY KEY NOT NULL, 
    [Email] NVARCHAR(255) NOT NULL, 
    [FirstName] NVARCHAR(50) NOT NULL,
    [LastName] NVARCHAR(50) NOT NULL,
);

CREATE TABLE [dbo].[Interviews]
(
    [Year] NVARCHAR(4) NOT NULL,
    [Quarter] NVARCHAR(1) NOT NULL,
    [Recruiter] UNIQUEIDENTIFIER NOT NULL,
    [Count] INT NULL,
    CONSTRAINT [PK_Interviews] PRIMARY KEY ([Year], [Quarter], [Recruiter]),
    CONSTRAINT [FK_Interviews_Users] FOREIGN KEY ([Recruiter]) REFERENCES [dbo].[Users]([ObjectId])
);

CREATE TABLE [dbo].[Hired]
(
    [id] [int] IDENTITY(1,1) NOT NULL,
    [Title] [nvarchar](max) NULL,
    [Status] [varchar](255) NULL,
    [Year] [varchar](255) NULL,
    [Quarter] [varchar](255) NULL,
    [CurrentAssignee] [varchar](255) NULL,
    [FoundBy] UNIQUEIDENTIFIER NULL,
    [RecruitmentSource] [varchar](255) NULL,
    [StatusDate] [date] NULL,
    CONSTRAINT [PK_Hired] PRIMARY KEY CLUSTERED,
    CONSTRAINT [FK_Hired_Users_FoundBy] FOREIGN KEY ([FoundBy]) REFERENCES [dbo].[Users]([ObjectId])
)

CREATE VIEW [dbo].[InterviewsQuarterlyMetrics] AS
SELECT i.[Year], i.[Quarter], i.[Count] as ReviewsPerformed, u.FirstName as RecruiterFirstname, u.LastName as RecruiterLastname, u.Email as RecruiterEmail, u.ObjectId as RecruiterObjectId
FROM Interviews i
JOIN Users u ON i.Recruiter = u.ObjectId;

CREATE VIEW [dbo].[FoundBySource] AS
SELECT [RecruitmentSource], [Year], [Quarter], COUNT(*) AS [Count]
FROM Hired
GROUP BY RecruitmentSource, Year, Quarter;

CREATE VIEW [dbo].[FoundByPerson] AS
SELECT FoundBy, Year, Quarter, COUNT(*) AS [Count], Email, FirstName, LastName
FROM [dbo].[Hired] as h
INNER JOIN [dbo].[Users] as u
ON h.FoundBy = u.ObjectId
GROUP BY FoundBy, Year, Quarter, Email, FirstName, LastName;
```