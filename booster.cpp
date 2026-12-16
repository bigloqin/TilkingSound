#include <windows.h>
#include <mmdeviceapi.h>
#include <audioclient.h>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <algorithm>

#pragma pack(push, 1)
struct DspConfig {
    float volume;
    float eq60;
    float eq150;
    float eq400;
    float eq1k;
    float eq4k;
    float eq12k;
    float stereoWidth;
    float limiterThresh;
    float compensation;
    int hardClip;
    int bypass;
    int active;
    float peakL;
    float peakR;
};
#pragma pack(pop)

struct Biquad {
    float b0 = 1.0f, b1 = 0.0f, b2 = 0.0f, a1 = 0.0f, a2 = 0.0f;
    float z1[2] = {0.0f, 0.0f};
    float z2[2] = {0.0f, 0.0f};

    void setPeaking(float fs, float f0, float q, float gainDb) {
        if (std::fabs(gainDb) < 0.05f) {
            b0 = 1.0f; b1 = 0.0f; b2 = 0.0f; a1 = 0.0f; a2 = 0.0f;
            return;
        }
        float A = std::pow(10.0f, gainDb / 40.0f);
        float w0 = 2.0f * 3.14159265f * f0 / fs;
        float cosW = std::cos(w0);
        float sinW = std::sin(w0);
        float alpha = sinW / (2.0f * q);

        float a0 = 1.0f + alpha / A;
        b0 = (1.0f + alpha * A) / a0;
        b1 = (-2.0f * cosW) / a0;
        b2 = (1.0f - alpha * A) / a0;
        a1 = (-2.0f * cosW) / a0;
        a2 = (1.0f - alpha / A) / a0;
    }

    inline float process(float in, int ch) {
        float out = b0 * in + z1[ch];
        z1[ch] = b1 * in - a1 * out + z2[ch];
        z2[ch] = b2 * in - a2 * out;
        return out;
    }
};

enum LOOPBACK_ACT_TYPE { ACT_DEFAULT = 0, ACT_PROCESS_LOOPBACK = 1 };
enum LOOPBACK_PROC_MODE { MODE_INCLUDE = 0, MODE_EXCLUDE = 1 };

struct LOOPBACK_PARAMS {
    DWORD TargetProcessId;
    LOOPBACK_PROC_MODE ProcessLoopbackMode;
};

struct ACTIVATION_PARAMS {
    LOOPBACK_ACT_TYPE ActivationType;
    LOOPBACK_PARAMS ProcessLoopbackParams;
};

static const GUID kIID_IAgileObject = {0x94ea2b94, 0xe9cc, 0x49e0, {0xc0, 0xff, 0xee, 0x64, 0xca, 0x8f, 0x5b, 0x90}};
static const GUID kIID_Handler = {0x41d949ab, 0x9862, 0x444a, {0x80, 0xf6, 0xc2, 0x61, 0x33, 0x4d, 0xa5, 0xeb}};
static const GUID kIID_IAudioClient = {0x1cb9ad4c, 0xdbfa, 0x4c32, {0xb1, 0x78, 0xc2, 0xf5, 0x68, 0xa7, 0x03, 0xb2}};
static const GUID kIID_IAudioCaptureClient = {0xc8adbd64, 0xe71e, 0x48a0, {0xa4, 0xde, 0x18, 0x5c, 0x39, 0x5c, 0xd3, 0x17}};
static const GUID kIID_IAudioRenderClient = {0xf294acfc, 0x3146, 0x4483, {0xa7, 0xbf, 0xad, 0xdc, 0xa7, 0xc2, 0x60, 0xe2}};

class ActivationHandler final : public IActivateAudioInterfaceCompletionHandler {
    std::atomic<LONG> m_ref{1};
public:
    HANDLE eventHandle;
    IAudioClient* client = nullptr;

    ActivationHandler() : eventHandle(CreateEventW(nullptr, FALSE, FALSE, nullptr)) {}
    ~ActivationHandler() { if (eventHandle) CloseHandle(eventHandle); }

    ULONG STDMETHODCALLTYPE AddRef() override { return ++m_ref; }
    ULONG STDMETHODCALLTYPE Release() override {
        ULONG r = --m_ref;
        if (r == 0) delete this;
        return r;
    }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID riid, void** ppv) override {
        if (!ppv) return E_POINTER;
        if (riid == IID_IUnknown || riid == kIID_Handler || riid == kIID_IAgileObject) {
            *ppv = static_cast<IActivateAudioInterfaceCompletionHandler*>(this);
            AddRef();
            return S_OK;
        }
        *ppv = nullptr;
        return E_NOINTERFACE;
    }
    HRESULT STDMETHODCALLTYPE ActivateCompleted(IActivateAudioInterfaceAsyncOperation* operation) override {
        IUnknown* punk = nullptr;
        HRESULT hr = E_FAIL;
        if (SUCCEEDED(operation->GetActivateResult(&hr, &punk)) && SUCCEEDED(hr) && punk) {
            punk->QueryInterface(kIID_IAudioClient, reinterpret_cast<void**>(&client));
            punk->Release();
        }
        SetEvent(eventHandle);
        return S_OK;
    }
};

using PFN_ActivateAsync = HRESULT(WINAPI*)(LPCWSTR, REFIID, PROPVARIANT*, IActivateAudioInterfaceCompletionHandler*, IActivateAudioInterfaceAsyncOperation**);

int main(int argc, char* argv[]) {
    if (argc < 3) return 1;
    DWORD targetPid = static_cast<DWORD>(std::strtoul(argv[1], nullptr, 10));
    int mode = std::atoi(argv[2]);

    HANDLE hMap = CreateFileMappingA(INVALID_HANDLE_VALUE, nullptr, PAGE_READWRITE, 0, sizeof(DspConfig), "Local\\TilkingSoundDSP");
    auto* cfg = static_cast<DspConfig*>(MapViewOfFile(hMap, FILE_MAP_ALL_ACCESS, 0, 0, sizeof(DspConfig)));
    if (!cfg) return 2;

    CoInitializeEx(nullptr, COINIT_MULTITHREADED);

    HMODULE hMmdev = LoadLibraryA("mmdevapi.dll");
    auto fnActivate = reinterpret_cast<PFN_ActivateAsync>(GetProcAddress(hMmdev, "ActivateAudioInterfaceAsync"));
    if (!fnActivate) return 3;

    ACTIVATION_PARAMS params{};
    params.ActivationType = ACT_PROCESS_LOOPBACK;
    params.ProcessLoopbackParams.TargetProcessId = (mode == 1) ? GetCurrentProcessId() : targetPid;
    params.ProcessLoopbackParams.ProcessLoopbackMode = (mode == 1) ? MODE_EXCLUDE : MODE_INCLUDE;

    PROPVARIANT prop{};
    prop.vt = VT_BLOB;
    prop.blob.cbSize = sizeof(params);
    prop.blob.pBlobData = reinterpret_cast<BYTE*>(&params);

    auto* handler = new ActivationHandler();
    IActivateAudioInterfaceAsyncOperation* pOp = nullptr;
    if (FAILED(fnActivate(L"VAD\\Process_Loopback", kIID_IAudioClient, &prop, handler, &pOp))) return 4;

    WaitForSingleObject(handler->eventHandle, 5000);
    if (pOp) pOp->Release();
    IAudioClient* pCapClient = handler->client;
    if (!pCapClient) return 5;

    WAVEFORMATEX wfx{};
    wfx.wFormatTag = WAVE_FORMAT_IEEE_FLOAT;
    wfx.nChannels = 2;
    wfx.nSamplesPerSec = 48000;
    wfx.wBitsPerSample = 32;
    wfx.nBlockAlign = 8;
    wfx.nAvgBytesPerSec = 48000 * 8;

    DWORD capFlags = AUDCLNT_STREAMFLAGS_LOOPBACK | AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM | AUDCLNT_STREAMFLAGS_SRC_DEFAULT_QUALITY;
    if (FAILED(pCapClient->Initialize(AUDCLNT_SHAREMODE_SHARED, capFlags, 200000, 0, &wfx, nullptr))) return 6;

    IAudioCaptureClient* pCapture = nullptr;
    pCapClient->GetService(kIID_IAudioCaptureClient, reinterpret_cast<void**>(&pCapture));

    IMMDeviceEnumerator* pEnum = nullptr;
    CoCreateInstance(__uuidof(MMDeviceEnumerator), nullptr, CLSCTX_ALL, __uuidof(IMMDeviceEnumerator), reinterpret_cast<void**>(&pEnum));
    IMMDevice* pDev = nullptr;
    pEnum->GetDefaultAudioEndpoint(eRender, eConsole, &pDev);
    IAudioClient* pRenClient = nullptr;
    pDev->Activate(kIID_IAudioClient, CLSCTX_ALL, nullptr, reinterpret_cast<void**>(&pRenClient));

    DWORD renFlags = AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM | AUDCLNT_STREAMFLAGS_SRC_DEFAULT_QUALITY;
    if (FAILED(pRenClient->Initialize(AUDCLNT_SHAREMODE_SHARED, renFlags, 200000, 0, &wfx, nullptr))) return 7;

    IAudioRenderClient* pRender = nullptr;
    pRenClient->GetService(kIID_IAudioRenderClient, reinterpret_cast<void**>(&pRender));
    UINT32 renBufferFrames = 0;
    pRenClient->GetBufferSize(&renBufferFrames);

    pCapClient->Start();
    pRenClient->Start();

    Biquad bands[6];
    const float freqs[6] = {60.0f, 150.0f, 400.0f, 1000.0f, 4000.0f, 12000.0f};
    const float qs[6] = {0.9f, 1.0f, 1.1f, 1.1f, 1.0f, 0.8f};
    float lastGains[6] = {999.0f, 999.0f, 999.0f, 999.0f, 999.0f, 999.0f};

    while (cfg->active) {
        float curGains[6] = {cfg->eq60, cfg->eq150, cfg->eq400, cfg->eq1k, cfg->eq4k, cfg->eq12k};
        for (int b = 0; b < 6; ++b) {
            if (std::fabs(curGains[b] - lastGains[b]) > 0.01f) {
                bands[b].setPeaking(48000.0f, freqs[b], qs[b], curGains[b]);
                lastGains[b] = curGains[b];
            }
        }

        UINT32 packetLength = 0;
        pCapture->GetNextPacketSize(&packetLength);

        while (packetLength > 0) {
            BYTE* pData = nullptr;
            UINT32 numFrames = 0;
            DWORD flags = 0;

            if (SUCCEEDED(pCapture->GetBuffer(&pData, &numFrames, &flags, nullptr, nullptr))) {
                UINT32 padding = 0;
                pRenClient->GetCurrentPadding(&padding);
                UINT32 avail = renBufferFrames - padding;

                if (avail >= numFrames && numFrames > 0) {
                    BYTE* pOut = nullptr;
                    if (SUCCEEDED(pRender->GetBuffer(numFrames, &pOut))) {
                        float maxL = 0.0f;
                        float maxR = 0.0f;

                        if (flags & AUDCLNT_BUFFERFLAGS_SILENT) {
                            std::memset(pOut, 0, numFrames * 8);
                        } else {
                            const auto* in = reinterpret_cast<const float*>(pData);
                            auto* out = reinterpret_cast<float*>(pOut);

                            const float comp = cfg->compensation;
                            const float vol = cfg->volume;
                            const float width = cfg->stereoWidth;
                            const float thresh = std::max(0.05f, cfg->limiterThresh);
                            const int hard = cfg->hardClip;
                            const int bypass = cfg->bypass;

                            for (UINT32 i = 0; i < numFrames; ++i) {
                                float l = in[i * 2] * comp;
                                float r = in[i * 2 + 1] * comp;

                                if (!bypass) {
                                    for (int b = 0; b < 6; ++b) {
                                        l = bands[b].process(l, 0);
                                        r = bands[b].process(r, 1);
                                    }

                                    float mid = 0.5f * (l + r);
                                    float side = 0.5f * (l - r) * width;
                                    l = (mid + side) * vol;
                                    r = (mid - side) * vol;

                                    if (hard) {
                                        l = std::max(-thresh, std::min(thresh, l));
                                        r = std::max(-thresh, std::min(thresh, r));
                                    } else {
                                        l = thresh * std::tanh(l / thresh);
                                        r = thresh * std::tanh(r / thresh);
                                    }
                                }

                                out[i * 2] = l;
                                out[i * 2 + 1] = r;

                                float al = std::fabs(l);
                                float ar = std::fabs(r);
                                if (al > maxL) maxL = al;
                                if (ar > maxR) maxR = ar;
                            }
                        }
                        cfg->peakL = maxL;
                        cfg->peakR = maxR;
                        pRender->ReleaseBuffer(numFrames, 0);
                    }
                }
                pCapture->ReleaseBuffer(numFrames);
            }
            pCapture->GetNextPacketSize(&packetLength);
        }
        Sleep(2);
    }

    pCapClient->Stop();
    pRenClient->Stop();
    return 0;
}
