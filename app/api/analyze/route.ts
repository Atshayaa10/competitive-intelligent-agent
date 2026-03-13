import { NextResponse } from 'next/server';
import { exec } from 'child_process';
import { promisify } from 'util';

const execPromise = promisify(exec);

export async function POST(req: Request) {
  try {
    const { url } = await req.json();

    if (!url) {
      return NextResponse.json({ error: 'URL is required' }, { status: 400 });
    }

    // Executing the Python backend via CLI
    // Ensure the path is correct for Windows venv
    const pythonPath = 'backend\\venv\\Scripts\\python'; 
    const scriptPath = 'backend/main.py';
    
    try {
      const { stdout, stderr } = await execPromise(`${pythonPath} ${scriptPath} --url "${url}"`);
      
      if (stderr && !stdout) {
        console.error('Python Error:', stderr);
        return NextResponse.json({ error: 'Backend execution failed' }, { status: 500 });
      }

      // The Python script prints the JSON result to stdout
      const result = JSON.parse(stdout);
      return NextResponse.json(result);

    } catch (execError: any) {
      console.error('Execution error:', execError);
      return NextResponse.json({ error: 'Failed to execute analysis agent' }, { status: 500 });
    }

  } catch (error) {
    console.error('Analysis error:', error);
    return NextResponse.json({ error: 'Internal Server Error' }, { status: 500 });
  }
}
