using Microsoft.AspNetCore.SignalR;

var builder = WebApplication.CreateBuilder(args);

// Add Azure App Configuration
var appConfigConnectionString = Environment.GetEnvironmentVariable("AZURE_APP_CONFIG_CONNECTION_STRING");
var appConfigLabel = Environment.GetEnvironmentVariable("AZURE_APP_CONFIG_LABEL") ?? "local";

if (!string.IsNullOrEmpty(appConfigConnectionString))
{
    builder.Configuration.AddAzureAppConfiguration(options =>
    {
        options.Connect(appConfigConnectionString)
               .Select("*", appConfigLabel);
    });
}

builder.Services.AddSignalR();
builder.Services.AddCors(options =>
{
    options.AddDefaultPolicy(policy =>
    {
        policy.AllowAnyOrigin()
              .AllowAnyMethod()
              .AllowAnyHeader();
    });
});

var app = builder.Build();

app.UseCors();

app.MapHub<VoiceHub>("/voiceHub");

app.MapGet("/health", () => Results.Ok(new
{
    status = "healthy",
    service = "SIRE Backend",
    mode = "SignalR"
}));

app.MapGet("/", () => "SIRE Backend - Voice AI Service");

var port = Environment.GetEnvironmentVariable("PORT") ?? "5152";
app.Urls.Add($"http://0.0.0.0:{port}");

Console.WriteLine($"SIRE Backend starting on port {port}");
app.Run();

public class VoiceHub : Hub
{
    private static readonly Dictionary<string, string> PythonClients = new();

    public async Task RegisterPythonClient()
    {
        PythonClients[Context.ConnectionId] = "active";
        Console.WriteLine($"Python client registered: {Context.ConnectionId}");
    }

    public async Task RegisterClient()
    {
        Console.WriteLine($"Frontend client registered: {Context.ConnectionId}");
    }

    public async Task StartSession(string sessionId)
    {
        Console.WriteLine($"Starting session: {sessionId}");
        // Forward to Python clients
        await Clients.Others.SendAsync("PythonStartSession", sessionId);
    }

    public async Task SendAudio(string sessionId, string audioData)
    {
        // Forward audio to Python speech service
        await Clients.Others.SendAsync("PythonSendAudio", sessionId, audioData);
    }

    public async Task StopSession(string sessionId)
    {
        Console.WriteLine($"Stopping session: {sessionId}");
        await Clients.Others.SendAsync("PythonStopSession", sessionId);
    }

    // Results from Python service back to frontend
    public async Task PythonPartialResult(string sessionId, string text)
    {
        await Clients.Others.SendAsync("PartialResult", sessionId, text);
    }

    public async Task PythonFinalResult(string sessionId, string text)
    {
        await Clients.Others.SendAsync("FinalResult", sessionId, text);
    }

    public async Task PythonNLUResult(string sessionId, object result)
    {
        await Clients.Others.SendAsync("NLUResult", sessionId, result);
    }

    public override async Task OnDisconnectedAsync(Exception? exception)
    {
        PythonClients.Remove(Context.ConnectionId);
        await base.OnDisconnectedAsync(exception);
    }
}
