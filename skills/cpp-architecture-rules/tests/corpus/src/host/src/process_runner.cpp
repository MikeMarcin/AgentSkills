#include "process_runner.hpp"

namespace demo::host {

int run_tool(const QString& aProgram)
{
    QProcess process;
    process.setProcessChannelMode(QProcess::MergedChannels);
    process.start(aProgram, {});
    process.waitForFinished();
    return process.exitCode();
}

} // namespace demo::host
